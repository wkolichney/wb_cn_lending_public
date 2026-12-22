import pandas as pd
from sqlalchemy import inspect, text
import os
import re
from datetime import date

def _check(ok, msg):
    """Stop the pipeline with a readable message (unlike assert, can't be switched off)."""
    if not ok:
        raise ValueError(msg)


def read_country_project_data(wb_path, wb_option, country_path, country_option):
    """Read country_alternate.csv and the WB project xlsx (local path or the API url).
    Also returns cell A1 of the WB sheet, which holds the 'data as of' timestamp."""
    country_alt_import = pd.read_csv(country_path, **country_option)
    xls = pd.ExcelFile(wb_path)  # one download/open, parsed twice
    proj_import = xls.parse(**wb_option)
    wb_header = xls.parse(sheet_name=wb_option['sheet_name'], header=None, nrows=1).iloc[0, 0]
    return country_alt_import, proj_import, wb_header


def wb_as_of_date(wb_header, pattern):
    """'World Bank Projects, data as of 11/26/2026 14:00:37 EST' -> date(2026, 11, 26)"""
    found = re.search(pattern, str(wb_header))
    _check(found, f"no 'data as of' date in WB header cell A1: {wb_header!r}")
    return pd.to_datetime(found.group(1), format="%m/%d/%Y").date()


def post_check_read_country_project_data(country_alt_import, proj_import, expected_proj_col):
    """c_alt has its 3 columns and no null names; WB file still has the columns this was built on."""
    _check(list(country_alt_import.columns) == ['iso3', 'iso2', 'countryshortname'],
           f"country_alternate columns changed: {list(country_alt_import.columns)}")
    _check(country_alt_import['countryshortname'].notna().all(),
           "country_alternate has null countryshortname")
    missing = set(expected_proj_col) - set(proj_import.columns)
    _check(not missing, f"WB project file is missing columns: {missing}")
    _check(proj_import['id'].is_unique, "WB project id is not unique")

def country_fill_na(country_alt_import, iso2_override):
    """Apply iso2 overrides, then fill missing iso2 from another row with the same iso3."""
    df = country_alt_import.copy()
    for iso3, iso2 in iso2_override.items():
        df.loc[df['iso3'] == iso3, 'iso2'] = iso2
    df['iso2'] = df['iso2'].fillna(df.groupby('iso3')['iso2'].transform('first'))
    return df

def post_check_country_fill_na(country_alt_import, country_alt_df_clean):
    """Fill never adds nulls, and every row with an iso3 now has an iso2."""
    before = country_alt_import['iso2'].isna().sum()
    after = country_alt_df_clean['iso2'].isna().sum()
    _check(after <= before, f"iso2 nulls went up: {before} -> {after}")
    has_iso3 = country_alt_df_clean['iso3'].notna()
    _check(country_alt_df_clean.loc[has_iso3, 'iso2'].notna().all(),
           "some rows with an iso3 still have no iso2")
    print(f"  iso2 nulls: {before} -> {after}")

def pre_check_project_join_iso(country_alt_df_clean):
    """A repeated name in country_alternate would duplicate project rows in the join."""
    name = country_alt_df_clean['countryshortname']
    dups = name[name.duplicated(keep=False)]
    _check(dups.empty, f"duplicate countryshortname in country_alternate: {sorted(dups.unique())}")


def project_join_iso(country_alt_df_clean, proj_import):
    """Left join, so every project is kept; regional project get iso3 = NULL."""
    proj_iso = (proj_import[['countryshortname']].drop_duplicates()
                .merge(country_alt_df_clean, on='countryshortname', how='left'))
    return proj_import.merge(proj_iso, on='countryshortname', how='left')

def post_project_join_iso(proj_import, proj_df_merge):
    """No rows lost or gained; report how many project have no iso3."""
    _check(len(proj_df_merge) == len(proj_import),
           f"join changed row count: {len(proj_import)} -> {len(proj_df_merge)}")
    no_iso = proj_df_merge['iso3'].isna()
    examples = sorted(proj_df_merge.loc[no_iso, 'countryshortname'].dropna().unique())[:5]
    print(f"  {no_iso.sum()} project have no iso3, e.g. {examples}")



def country_prefer_proj_name(proj_import, country_alt_df_clean, name_override):
    """One row per iso3, named the way the WB project name it."""
    proj_names = set(proj_import['countryshortname'].dropna())
    alias = (country_alt_df_clean
             .dropna(subset=['iso3'])
             .assign(in_proj=lambda d: d['countryshortname'].isin(proj_names)))

    country = (alias.sort_values(['iso3', 'in_proj'], ascending=[True, False])
                    .drop_duplicates('iso3')
                    [['iso3', 'iso2', 'countryshortname']]
                    .reset_index(drop=True))

    for iso3, name in name_override.items():
        country.loc[country['iso3'] == iso3, 'countryshortname'] = name

    region = (proj_import[['countryshortname', 'regionname']]
              .merge(alias[['countryshortname', 'iso3']], on='countryshortname')
              .groupby('iso3')['regionname'].first())
    country['regionname'] = country['iso3'].map(region)
    return country

def transform_sql(proj_df_merge, country, country_alt_df_clean,
                  sql_col, null_like, date_col, bool_map):
    """Shape each df to its table. Returns {table: df} in insert order."""
    # country_alternate: iso3 is NOT NULL in the table
    c_alt = country_alt_df_clean.dropna(subset=['iso3'])

    # project
    proj = proj_df_merge.rename(columns={'id': 'project_id'})
    proj = proj.mask(proj.isin(null_like))
    for col in date_col:
        proj[col] = pd.to_datetime(proj[col], format='ISO8601', utc=True).dt.date
    for col, mapping in bool_map.items():
        proj[col] = proj[col].map(mapping)

    frames = {'country': country, 'country_alternate': c_alt, 'project': proj}
    return {table: frames[table][cols].copy() for table, cols in sql_col.items()}



def pre_check_sql_insert(inserts, char1_col):
    """Catch PK / FK / NOT NULL / length problems here instead of as a MySQL error."""
    country, c_alt, proj = inserts['country'], inserts['country_alternate'], inserts['project']

    for df, pk, table in [(country, 'iso3', 'country'),
                          (c_alt, 'countryshortname', 'country_alternate'),
                          (proj, 'project_id', 'project')]:
        _check(df[pk].notna().all() and df[pk].is_unique, f"{table}.{pk} has nulls or duplicates")

    _check(country['iso2'].notna().all(), "country.iso2 has nulls")
    _check(c_alt['iso3'].notna().all(), "country_alternate.iso3 has nulls")
    _check(country['iso3'].str.len().eq(3).all(), "country.iso3 not all 3 chars")
    _check(country['iso2'].str.len().eq(2).all(), "country.iso2 not all 2 chars")

    known = set(country['iso3'])
    bad_alt = set(c_alt['iso3']) - known
    bad_proj = set(proj['iso3'].dropna()) - known
    _check(not bad_alt, f"country_alternate iso3 not in country: {bad_alt}")
    _check(not bad_proj, f"project iso3 not in country: {bad_proj}")

    for col in char1_col:
        vals = proj[col].dropna().astype(str)
        too_long = vals[vals.str.len() > 1].unique()
        _check(len(too_long) == 0, f"project.{col} has values over 1 char: {too_long[:5]}")



def build_load_log(inserts, wb_path, wb_as_of, c_alt_path):
    """One row per source. country_alternate.csv is hand-made, so its as_of_date
    is the file's last-modified date (local time)."""
    c_alt_as_of = date.fromtimestamp(os.path.getmtime(c_alt_path))
    return pd.DataFrame([
        {'source': 'wb_project', 'as_of_date': wb_as_of,
         'source_file': wb_path, 'row_count': len(inserts['project'])},
        {'source': 'country_alternate', 'as_of_date': c_alt_as_of,
         'source_file': c_alt_path, 'row_count': len(inserts['country_alternate'])},
    ])


def sql_insert(engine, inserts, load_log, insert_option):
    """Empty the data tables, insert them, then append to load_log, all in one
    transaction (any failure = nothing kept, so the log only records loads that landed).
    load_log is history: appended to, never emptied.
    Refuses to run if a table is missing, so to_sql can't invent one."""
    missing = (set(inserts) | {'load_log'}) - set(inspect(engine).get_table_names())
    _check(not missing, f"tables not in db, run the CREATE scripts first: {missing}")

    with engine.begin() as con:
        for table in reversed(list(inserts)):  # children first, for the FKs
            con.execute(text(f"DELETE FROM `{table}`"))
        for table, df in inserts.items():
            df.to_sql(table, con=con, **insert_option)
        load_log.to_sql('load_log', con=con, **insert_option)

def post_sql_insert(engine, inserts):
    """Row counts in the db match what was sent."""
    with engine.connect() as con:
        for table, df in inserts.items():
            n = con.execute(text(f"SELECT COUNT(*) FROM `{table}`")).scalar()
            _check(n == len(df), f"{table}: sent {len(df)} rows, db has {n}")
            print(f"  {table}: {n} rows")