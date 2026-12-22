import io
import os
from datetime import date

import pandas as pd
import requests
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


def read_raw(url, params, snapshot, fresh_pull):
    if os.path.exists(snapshot) and not fresh_pull:
        print(f"  reading snapshot {snapshot}")
        return pd.read_csv(snapshot, low_memory=False)
    r = requests.get(url, params=params, timeout=300)
    r.raise_for_status()
    raw = pd.read_csv(io.StringIO(r.text), low_memory=False)
    os.makedirs(os.path.dirname(snapshot), exist_ok=True)
    raw.to_csv(snapshot, index=False)
    return raw


def post_check_read(raw, expected):
    """One donor (the total), one measure, current prices, millions: so nothing gets summed."""
    for col, want in expected.items():
        got = set(raw[col].unique())
        _check(got == {want}, f"{col}: expected only {want!r}, got {got}")
    _check(not raw.duplicated(["RECIPIENT", "TIME_PERIOD"]).any(), "duplicate recipient-year")
    print(f"  {len(raw)} rows, {raw['RECIPIENT'].nunique()} recipients, "
          f"{raw['TIME_PERIOD'].min()}-{raw['TIME_PERIOD'].max()}; one donor (ALLD), US$ millions, current prices")


######## transform ########

def keep_countries(raw, countries, iso3_recode, year_min, year_max):
    df = raw[raw["TIME_PERIOD"].between(year_min, year_max)].copy()
    df["iso3"] = df["RECIPIENT"].replace(iso3_recode)
    return df[df["iso3"].isin(countries)].copy(), df


def post_check_keep_countries(df, kept, countries):
    """Unmatched recipients should be regions, income groups and multilaterals, plus a few non-borrowers."""
    dropped = df.loc[~df["iso3"].isin(countries), ["RECIPIENT", "Recipient"]].drop_duplicates()
    looks_iso3 = dropped[dropped["RECIPIENT"].str.fullmatch(r"[A-Z]{3}")]
    print(f"  rows {len(df)} -> {len(kept)}")
    print(f"  dropped 3-letter codes (non-borrowers? check): {looks_iso3.values.tolist()}")
    print(f"  borrowers with no ODA row: {sorted(countries - set(kept['iso3']))}")
    neg = (kept["OBS_VALUE"] < 0).sum()
    print(f"  negative net ODA values: {neg} (keep them; log() can't, asinh() can)")


def transform_sql(kept, rename, sql_col):
    df = kept.rename(columns=rename)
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
    bad = set(inserts["dac_oda"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, snapshot):
    return pd.DataFrame([{"source": "oecd_dac2a", "as_of_date": date.fromtimestamp(os.path.getmtime(snapshot)),
                          "source_file": snapshot, "row_count": len(inserts["dac_oda"])}])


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
