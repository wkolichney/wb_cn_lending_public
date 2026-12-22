"""Roll WB project sectors up to harmonized major sectors; load major_sector + project_sector.

Steps (wired together in main.py):
1. read the Sectors sheet of the WB projects xlsx
2. add each project's approval year from the project table
3. move (Historic)Urban Development rows to FY17 majors, by sub sector
4. rename majors: FY17/(Historic) -> FY17 names; rows from the cutover year on -> 2025 names
5. build the major_sector lookup and the project_sector rows
6. insert (full refresh) + load_log

Checks raise ValueError with a readable message; anything worth knowing but not wrong
is printed. Settings live in config.py.
"""
import re

import pandas as pd
from sqlalchemy import inspect, text

OLD_LABEL_PATTERN = r"^FY17 - |^\(Historic\)"


def _check(ok, msg):
    """Stop the pipeline with a readable message (unlike assert, can't be switched off)."""
    if not ok:
        raise ValueError(msg)


# ---------------------------------------------------------------------------
# 1. Read the Sectors sheet
# ---------------------------------------------------------------------------

def read_sector_data(wb_path, sector_option, rename):
    """Read the Sectors sheet (local path or the live url) and rename to SQL columns.
    Also returns cell A1, which holds the 'data as of' timestamp."""
    xls = pd.ExcelFile(wb_path)  # one download/open, parsed twice
    sector_import = xls.parse(**sector_option).rename(columns=rename)
    wb_header = xls.parse(sheet_name=sector_option['sheet_name'], header=None, nrows=1).iloc[0, 0]
    return sector_import, wb_header


def wb_as_of_date(wb_header, pattern):
    """'World Bank Projects, data as of 11/26/2026 14:02:38 EST' -> date(2026, 11, 26)"""
    found = re.search(pattern, str(wb_header))
    _check(found, f"no 'data as of' date in WB header cell A1: {wb_header!r}")
    return pd.to_datetime(found.group(1), format="%m/%d/%Y").date()


def post_check_read_sector_data(sector_import, rename):
    """WB columns are the ones this was built on; ids and percents are filled in,
    and percents are whole numbers (sector_percent is INT NOT NULL)."""
    _check(list(sector_import.columns) == list(rename.values()),
           f"Sectors sheet columns changed: {list(sector_import.columns)}; expected raw {list(rename)}")
    _check(not sector_import.empty, "Sectors sheet is empty")
    _check(sector_import['project_id'].notna().all(), "Sectors sheet has null project ids")

    pct = sector_import['sector_percent']
    _check(pct.notna().all(), f"{pct.isna().sum()} rows with null sector_percent")
    not_whole = pct[pd.to_numeric(pct, errors='coerce').mod(1).ne(0)]
    _check(not_whole.empty, f"sector_percent values that aren't whole numbers: {not_whole.unique()[:5].tolist()}")

    print(f"  {len(sector_import)} rows, {sector_import['project_id'].nunique()} projects, "
          f"{sector_import['major_sector_name'].isna().sum()} with no major sector")


# ---------------------------------------------------------------------------
# 2. Approval year from the project table
# ---------------------------------------------------------------------------

def pre_check_read_project_year(engine, project_table):
    """Table and columns exist, so a typo in config gives a clear error, not a SQL one."""
    table = project_table['table']
    insp = inspect(engine)
    _check(insp.has_table(table), f"table {table!r} not in the database")
    cols = {c['name'] for c in insp.get_columns(table)}
    for key in ('project_id_col', 'date_col'):
        _check(project_table[key] in cols, f"{table!r} has no column {project_table[key]!r}")


def read_project_year(engine, project_table):
    """project_id -> approval_year (Int64; NULL date -> <NA>)."""
    id_col, date_col, table = project_table['project_id_col'], project_table['date_col'], project_table['table']
    df = pd.read_sql(text(f"SELECT {id_col}, {date_col} FROM {table}"), con=engine)
    df = df.rename(columns={id_col: 'project_id'})
    df['approval_year'] = pd.to_datetime(df[date_col]).dt.year.astype('Int64')
    return df[['project_id', 'approval_year']]


def add_approval_year(sector_import, project_year):
    """Left join, so every sector row is kept."""
    return sector_import.merge(project_year, on='project_id', how='left')


def post_check_add_approval_year(sector_import, sector_df, project_year):
    """No rows gained or lost; every project_id is in the project table (it's a foreign key).
    Rows with no approval year count as pre-cutover (FY17 names)."""
    _check(len(sector_df) == len(sector_import),
           f"join changed row count: {len(sector_import)} -> {len(sector_df)} (project_id repeated in project?)")
    unknown = set(sector_import['project_id']) - set(project_year['project_id'])
    _check(not unknown, f"{len(unknown)} sector project_ids not in the project table "
                        f"(different WB pull?): {sorted(unknown)[:5]}")
    no_year = sector_df['approval_year'].isna()
    print(f"  {no_year.sum()} rows with no approval year (get FY17 names)")


# ---------------------------------------------------------------------------
# 3. (Historic)Urban Development -> FY17 majors, by sub sector
# ---------------------------------------------------------------------------

def fy17_code_to_name(fy17_dict):
    """{'AX': 'Agriculture, Fishing and Forestry', ...} from the FY17 dict's values.
    Fails if one code points at two names."""
    out = {}
    for code, name in fy17_dict.values():
        if not code:
            continue
        _check(out.get(code, name) == name, f"FY17 code {code!r} maps to both {out.get(code)!r} and {name!r}")
        out[code] = name
    return out


def pre_check_remap_urban(urban_remap, code_to_name):
    """Every code is an FY17 code, and no sub sector is listed under two codes."""
    bad = set(urban_remap) - set(code_to_name)
    _check(not bad, f"URBAN_DEVELOPMENT_SUBSECTOR_REMAP codes not in the FY17 dict: {bad}")
    subs = [s for lst in urban_remap.values() for s in lst]
    dups = {s for s in subs if subs.count(s) > 1}
    _check(not dups, f"sub sectors listed under more than one code: {dups}")


def remap_urban_subsector(sector_df, urban_remap, code_to_name):
    """Where sub_sector is one of the urban ones, set major_sector_name to its FY17 major."""
    sub_to_major = {s: code_to_name[code] for code, subs in urban_remap.items() for s in subs}
    df = sector_df.copy()
    mask = df['sub_sector'].isin(sub_to_major)
    df.loc[mask, 'major_sector_name'] = df.loc[mask, 'sub_sector'].map(sub_to_major)
    return df


def post_check_remap_urban(sector_df, remapped_df, urban_major_raw):
    """Same rows; no row is left under the urban major (it has no FY17 or 2025 name)."""
    _check(len(remapped_df) == len(sector_df), "urban remap changed row count")
    left = remapped_df[remapped_df['major_sector_name'] == urban_major_raw]
    _check(left.empty, f"{len(left)} rows still {urban_major_raw!r}, sub sectors not in the remap: "
                       f"{left['sub_sector'].unique()[:5].tolist()}")
    moved = sector_df['major_sector_name'].ne(remapped_df['major_sector_name']).fillna(False)
    was_urban = sector_df['major_sector_name'].eq(urban_major_raw).fillna(False)
    print(f"  {was_urban.sum()} urban rows moved: "
          f"{remapped_df.loc[was_urban, 'major_sector_name'].value_counts().to_dict()}")
    other = moved & ~was_urban
    if other.any():
        print(f"  [warn] {other.sum()} non-urban rows also moved (urban sub sector under another major)")


# ---------------------------------------------------------------------------
# 4. Rename majors to FY17 / 2025 names
# ---------------------------------------------------------------------------

def _is_new(df, first_year):
    """True where approval year >= first_year; no year counts as old."""
    return df['approval_year'].ge(first_year).fillna(False).astype(bool)


def pre_check_rename_major_sector(sector_df, fy17_dict, y2025_dict):
    """Every raw major name is a key in one of the dicts; otherwise it would go in unrenamed."""
    known = set(fy17_dict) | set(y2025_dict)
    unknown = set(sector_df['major_sector_name'].dropna()) - known
    _check(not unknown, f"major sectors in no rename dict: {sorted(unknown)}")
    unused = known - set(sector_df['major_sector_name'].dropna())
    if unused:
        print(f"  dict keys not in the data (typo or unused): {sorted(unused)}")


def rename_major_sector(sector_df, fy17_dict, y2025_dict, first_year):
    """1. FY17 / (Historic) -> FY17 names, all rows regardless of year ('' -> NULL).
    2. Rows approved in first_year or later -> 2025 names."""
    rename_fy17 = {k: (v[1] or pd.NA) for k, v in fy17_dict.items()}
    rename_2025 = {k: v[1] for k, v in y2025_dict.items()}
    df = sector_df.copy()
    col = 'major_sector_name'

    mask = df[col].isin(rename_fy17.keys())
    df.loc[mask, col] = df.loc[mask, col].map(rename_fy17)

    mask = df[col].isin(rename_2025.keys()) & _is_new(df, first_year)
    df.loc[mask, col] = df.loc[mask, col].map(rename_2025)
    return df


def post_check_rename_major_sector(before_df, after_df, fy17_dict, y2025_dict, first_year):
    """Same rows; no FY17-/(Historic) label left; new NULLs only come from keys set to ''.
    Rows named from the other taxonomy than their year suggests are printed, not stopped."""
    _check(len(after_df) == len(before_df), "rename changed row count")
    raw, ms = before_df['major_sector_name'], after_df['major_sector_name']

    leftover = ms[ms.str.contains(OLD_LABEL_PATTERN, na=False)].unique()
    _check(len(leftover) == 0, f"old FY17/(Historic) labels left after rename: {leftover[:5].tolist()}")

    null_keys = {k for k, v in fy17_dict.items() if not v[1]}
    new_null = ms.isna() & raw.notna()
    surprise = raw[new_null & ~raw.isin(null_keys)].unique()
    _check(len(surprise) == 0, f"unexpected NULLs from: {surprise[:5].tolist()}")

    fy17_names = {v[1] for v in fy17_dict.values() if v[1]}
    y2025_names = {v[1] for v in y2025_dict.values()}
    is_new = _is_new(after_df, first_year)
    off_new = ms[is_new & ms.notna() & ~ms.isin(y2025_names)]
    off_old = ms[~is_new & ms.notna() & ~ms.isin(fy17_names)]
    if not off_new.empty:
        print(f"  [warn] {first_year}+ rows with a non-2025 name: {off_new.value_counts().to_dict()}")
    if not off_old.empty:
        print(f"  [warn] pre-{first_year} rows with a non-FY17 name: {off_old.value_counts().to_dict()}")

    print(f"  {new_null.sum()} rows set to NULL on purpose; {ms.isna().sum()} NULL in total (not inserted)")


# ---------------------------------------------------------------------------
# 5. Shape into SQL tables
# ---------------------------------------------------------------------------

def pre_check_build_sql_tables(renamed_df, is_infra, fy17_dict, y2025_dict):
    """Every major name in the data has an is_infra flag; every flag is for a real output name."""
    used = set(renamed_df['major_sector_name'].dropna())
    no_flag = used - set(is_infra)
    _check(not no_flag, f"major sectors with no MAJOR_SECTOR_IS_INFRA entry: {sorted(no_flag)}")
    outputs = {v[1] for v in fy17_dict.values() if v[1]} | {v[1] for v in y2025_dict.values()}
    stray = set(is_infra) - outputs
    _check(not stray, f"MAJOR_SECTOR_IS_INFRA names no rename dict produces (typo?): {sorted(stray)}")
    bad = {k: v for k, v in is_infra.items() if v not in (0, 1)}
    _check(not bad, f"is_infra must be 0 or 1: {bad}")


def build_sql_tables(renamed_df, is_infra, sql_col):
    """major_sector: every name in MAJOR_SECTOR_IS_INFRA. project_sector: rows with a major sector.
    Returns {table: df} in insert order (config.SQL_COL)."""
    frames = {
        'major_sector': pd.DataFrame(list(is_infra.items()), columns=['major_sector_name', 'is_infra']),
        'project_sector': renamed_df.dropna(subset=['major_sector_name']),
    }
    return {table: frames[table][cols].reset_index(drop=True) for table, cols in sql_col.items()}


def post_check_build_sql_tables(renamed_df, tables):
    """Lookup PK is unique; project_sector has no NULL in NOT NULL columns and only
    points at majors in the lookup (foreign key)."""
    lookup, ps = tables['major_sector'], tables['project_sector']
    _check(lookup['major_sector_name'].notna().all() and lookup['major_sector_name'].is_unique,
           "major_sector.major_sector_name has nulls or duplicates")
    for col in ('project_id', 'major_sector_name', 'sector_percent'):
        _check(ps[col].notna().all(), f"project_sector.{col} has nulls")
    orphans = set(ps['major_sector_name']) - set(lookup['major_sector_name'])
    _check(not orphans, f"project_sector majors not in major_sector: {sorted(orphans)}")

    unused = set(lookup['major_sector_name']) - set(ps['major_sector_name'])
    if unused:
        print(f"  majors in the lookup but on no row: {sorted(unused)}")
    dropped = renamed_df['major_sector_name'].isna()
    print(f"  dropped {dropped.sum()} rows with no major sector "
          f"({renamed_df.loc[dropped, 'project_id'].nunique()} projects)")
    for table, df in tables.items():
        print(f"  {table}: {len(df)} rows ready")


# ---------------------------------------------------------------------------
# 6. Insert
# ---------------------------------------------------------------------------

def pre_check_sql_insert(engine, tables, wb_as_of, project_source):
    """Tables (and load_log) exist, so to_sql can't invent one; every column exists.
    Prints a warning if the project table came from a different WB pull."""
    insp = inspect(engine)
    missing = (set(tables) | {'load_log'}) - set(insp.get_table_names())
    _check(not missing, f"tables not in db, run the CREATE scripts first: {missing}")
    for table, df in tables.items():
        db_cols = {c['name'] for c in insp.get_columns(table)}
        extra = set(df.columns) - db_cols
        _check(not extra, f"{table}: columns not in the db table: {extra}")

    with engine.connect() as con:
        project_as_of = con.execute(
            text("SELECT MAX(as_of_date) FROM load_log WHERE `source` = :s"), {'s': project_source}
        ).scalar()
    if project_as_of is None:
        print(f"  [warn] no {project_source!r} load in load_log; can't confirm the same WB pull")
    elif pd.to_datetime(project_as_of).date() != wb_as_of:
        print(f"  [warn] project table is from the {project_as_of} pull, sectors from {wb_as_of}")


def build_load_log(tables, wb_path, wb_as_of, source):
    """One row for this load."""
    return pd.DataFrame([{
        'source': source, 'as_of_date': wb_as_of,
        'source_file': wb_path, 'row_count': len(tables['project_sector']),
    }])


def sql_insert(engine, tables, load_log, insert_option):
    """Empty the data tables, insert them, then append to load_log, all in one
    transaction (any failure = nothing kept, so the log only records loads that landed).
    load_log is history: appended to, never emptied."""
    with engine.begin() as con:
        for table in reversed(list(tables)):  # children first, for the FKs
            con.execute(text(f"DELETE FROM `{table}`"))
        for table, df in tables.items():
            df.to_sql(table, con=con, **insert_option)
        load_log.to_sql('load_log', con=con, **insert_option)


def post_sql_insert(engine, tables):
    """Row counts in the db match what was sent."""
    with engine.connect() as con:
        for table, df in tables.items():
            n = con.execute(text(f"SELECT COUNT(*) FROM `{table}`")).scalar()
            _check(n == len(df), f"{table}: sent {len(df)} rows, db has {n}")
            print(f"  {table}: {n} rows")
