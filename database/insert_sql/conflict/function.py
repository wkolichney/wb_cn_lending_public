import os
from datetime import date

import pandas as pd
from sqlalchemy import inspect, text


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


######## read ########

def read_country(engine, not_a_country):
    """Real-country iso3 set (MySQL country) and name -> iso3 (MySQL country_alternate)."""
    with engine.connect() as con:
        iso3 = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
        c_alt = pd.read_sql("SELECT countryshortname, iso3 FROM country_alternate", con)
    found = set(not_a_country) - iso3
    _check(not found, f"NOT_A_COUNTRY codes not in the country table (typo?): {found}")
    c_alt = c_alt[~c_alt["iso3"].isin(not_a_country)]
    _check(c_alt["countryshortname"].is_unique, "country_alternate names not unique")
    return iso3 - set(not_a_country), dict(zip(c_alt["countryshortname"], c_alt["iso3"]))


def read_ucdp(path, cols):
    return pd.read_csv(path, usecols=cols)


def post_check_read(raw):
    _check(not raw.duplicated(["conflict_id", "year"]).any(), "duplicate conflict-year")
    _check(raw["intensity_level"].isin([1, 2]).all(), "intensity_level outside 1/2")
    _check(raw["type_of_conflict"].isin([1, 2, 3, 4]).all(), "type_of_conflict outside 1-4")
    print(f"  {len(raw)} conflict-years, {raw['year'].min()}-{raw['year'].max()}")


######## transform ########

def explode_location(raw, sep, year_min, year_max):
    """One row per conflict x year x location country."""
    df = raw[raw["year"].between(year_min, year_max)].copy()
    df["n_loc"] = df["location"].str.split(sep).str.len()
    df["n_gw"] = df["gwno_loc"].astype(str).str.split(",").str.len()
    df["location"] = df["location"].str.split(sep)
    return df.explode("location", ignore_index=True)


def post_check_explode(df):
    """Names and GW codes must line up one-to-one, or a comma split went wrong."""
    bad = df[df["n_loc"] != df["n_gw"]]
    _check(bad.empty, f"location names vs gwno_loc count mismatch: {bad[['conflict_id','year']].values.tolist()[:5]}")
    print(f"  {len(df)} conflict-year-country rows")


def attach_iso3(df, name_fix, name_to_iso3, expected_unmatched):
    df = df.assign(location=df["location"].replace(name_fix))
    df["iso3"] = df["location"].map(name_to_iso3)
    unmatched = set(df.loc[df["iso3"].isna(), "location"])
    surprise = unmatched - expected_unmatched
    _check(not surprise, f"UCDP names with no iso3 (would become fake peace years): {sorted(surprise)}")
    print(f"  dropped on purpose (not borrowers): {sorted(unmatched)}")
    return df.dropna(subset=["iso3"])


def post_check_attach(df, countries):
    """Report coverage; peace years are NOT rows here (the export makes them 0)."""
    window = df[df["year"].between(2000, 2021)]
    print(f"  {len(df)} rows; {window['iso3'].nunique()} countries with any conflict 2000-2021")
    for iso in ["RUS", "YEM"]:
        yrs = sorted(window.loc[window["iso3"] == iso, "year"].unique())
        print(f"  {iso}: {len(yrs)} conflict years 2000-2021 (both were 0 last time)")


def transform_sql(df, sql_col):
    return {t: df[cols].reset_index(drop=True) for t, cols in sql_col.items()}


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
    bad = set(inserts["ucdp_conflict"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, path):
    return pd.DataFrame([{"source": "ucdp_prio_acd_v26_1", "as_of_date": date.fromtimestamp(os.path.getmtime(path)),
                          "source_file": path, "row_count": len(inserts["ucdp_conflict"])}])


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
