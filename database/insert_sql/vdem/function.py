import os
from datetime import date

import pandas as pd
from sqlalchemy import inspect, text


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


######## read ########

def read_country_set(engine, not_a_country):
    """Real-country iso3 codes from the MySQL country table (DB_TARGET), minus WB regions."""
    with engine.connect() as con:
        iso3 = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    found = set(not_a_country) - iso3
    _check(not found, f"NOT_A_COUNTRY codes not in the country table (typo?): {found}")
    return iso3 - set(not_a_country)


def read_vdem(path, id_map, value_col):
    """Only the columns we use (the full file is ~200 MB, 4,000+ columns)."""
    return pd.read_csv(path, usecols=list(id_map) + value_col).rename(columns=id_map)


def post_check_read(raw, value_col):
    _check(not raw.duplicated(["iso3", "year"]).any(), "V-Dem has duplicate (country, year)")
    for col in value_col:
        lo, hi = raw[col].min(), raw[col].max()
        _check(0 <= lo and hi <= 1, f"{col} outside 0-1: {lo}..{hi}")
    print(f"  {len(raw)} rows, {raw['iso3'].nunique()} countries, {raw['year'].min()}-{raw['year'].max()}")


######## transform ########

def keep_countries(raw, countries, year_min, year_max):
    in_years = raw[raw["year"].between(year_min, year_max)]
    return in_years[in_years["iso3"].isin(countries)].copy(), in_years


def post_check_keep_countries(in_years, kept, countries, expected_unmatched):
    """Unmatched V-Dem codes must be the known list; report borrowers V-Dem doesn't cover."""
    unmatched = set(in_years["iso3"]) - countries
    surprise = unmatched - expected_unmatched
    _check(not surprise, f"new unmatched V-Dem codes (a borrower under another code?): {surprise}")
    print(f"  rows {len(in_years)} -> {len(kept)}; dropped codes: {sorted(unmatched)}")
    print(f"  borrowers V-Dem never covers: {sorted(countries - set(kept['iso3']))}")


def null_report(kept, value_col):
    for col in value_col:
        n = kept[col].isna()
        print(f"  {col}: {n.sum()} null, e.g. {sorted(kept.loc[n, 'iso3'].unique())[:6]}")


def transform_sql(kept, sql_col):
    return {t: kept[cols].reset_index(drop=True) for t, cols in sql_col.items()}


######## checks before insert ########

def pre_check_sql_insert(inserts, pk, countries):
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK")
        _check(set(df["iso3"]) <= countries, f"{table}: iso3 not in country")
        print(f"  {table}: {len(df)} rows ready")


def write_out(inserts, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for table, df in inserts.items():
        df.to_csv(os.path.join(out_dir, f"{table}.csv"), index=False)
    print(f"  wrote {list(inserts)} to {out_dir}")


######## insert ########

def check_db_countries(engine, inserts):
    with engine.connect() as con:
        db = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    bad = set(inserts["vdem"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, path, version):
    as_of = date.fromtimestamp(os.path.getmtime(path))
    return pd.DataFrame([{"source": version, "as_of_date": as_of,
                          "source_file": path, "row_count": len(inserts["vdem"])}])


def sql_insert(engine, inserts, load_log, insert_option):
    missing = (set(inserts) | {"load_log"}) - set(inspect(engine).get_table_names())
    _check(not missing, f"tables not in db, run create.sql first: {missing}")
    with engine.begin() as con:
        for table in reversed(list(inserts)):
            con.execute(text(f"DELETE FROM `{table}`"))
        for table, df in inserts.items():
            df.to_sql(table, con=con, **insert_option)
        load_log.to_sql("load_log", con=con, **insert_option)


def post_sql_insert(engine, inserts):
    with engine.connect() as con:
        for table, df in inserts.items():
            n = con.execute(text(f"SELECT COUNT(*) FROM `{table}`")).scalar()
            _check(n == len(df), f"{table}: sent {len(df)} rows, db has {n}")
            print(f"  {table}: {n} rows")
