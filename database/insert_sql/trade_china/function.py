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


def read_raw(url, headers, snapshot, fresh_pull):
    if os.path.exists(snapshot) and not fresh_pull:
        print(f"  reading snapshot {snapshot}")
        return pd.read_csv(snapshot, low_memory=False)
    r = requests.get(url, headers=headers, timeout=300)
    r.raise_for_status()
    raw = pd.read_csv(io.StringIO(r.text), low_memory=False)
    os.makedirs(os.path.dirname(snapshot), exist_ok=True)
    raw.to_csv(snapshot, index=False)
    return raw


def post_check_read(raw, raw_col, indicator_col, china, unit_check):
    missing = set(raw_col) - set(raw.columns)
    _check(not missing, f"IMTS is missing columns: {missing}")
    _check(set(raw["INDICATOR"]) == set(indicator_col), f"unexpected indicators {set(raw['INDICATOR'])}")
    _check(set(raw["COUNTERPART_COUNTRY"]) <= set(china), "unexpected counterpart")
    _check(not raw.duplicated(raw_col[:4]).any(), "duplicate reporter-indicator-counterpart-year")
    u = unit_check
    v = raw[(raw["COUNTRY"] == u["COUNTRY"]) & (raw["INDICATOR"] == u["INDICATOR"])
            & (raw["COUNTERPART_COUNTRY"] == u["COUNTERPART_COUNTRY"])
            & (raw["TIME_PERIOD"] == u["TIME_PERIOD"])]["OBS_VALUE"]
    _check(len(v) == 1 and u["range"][0] <= v.iloc[0] <= u["range"][1],
           f"unit check failed: {v.tolist()} not in {u['range']} (is OBS_VALUE still US$?)")
    print(f"  {len(raw)} rows, {raw['COUNTRY'].nunique()} reporters, "
          f"{raw['TIME_PERIOD'].min()}-{raw['TIME_PERIOD'].max()}; unit check ok (US$)")


######## transform ########

def recode_and_window(raw, iso3_recode, year_min, year_max):
    df = raw[raw["TIME_PERIOD"].between(year_min, year_max)].copy()
    df["iso3"] = df["COUNTRY"].replace(iso3_recode)
    return df


def sum_china(df, indicator_col):
    """Mainland + HK + Macao per reporter-year; stays NaN if none of the three reported."""
    wide = (df.groupby(["iso3", "TIME_PERIOD", "INDICATOR"])["OBS_VALUE"].sum(min_count=1)
              .unstack("INDICATOR").rename(columns=indicator_col).reset_index()
              .rename(columns={"TIME_PERIOD": "year"}))
    wide.columns.name = None
    return wide


def post_check_sum_china(df, wide, iso3_recode):
    """A recode must not merge two reporters into one country-year."""
    clash = df.groupby(["iso3", "TIME_PERIOD", "INDICATOR", "COUNTERPART_COUNTRY"])["COUNTRY"].nunique()
    _check((clash <= 1).all(), f"recode {iso3_recode} put two reporters in one country-year: "
                               f"{clash[clash > 1].index.tolist()[:5]}")
    print(f"  {len(wide)} reporter-years")


def keep_countries(wide, countries, value_col):
    kept = wide[wide["iso3"].isin(countries)]
    return kept[kept[value_col].notna().any(axis=1)].copy()


def post_check_keep_countries(wide, kept, countries):
    print(f"  rows {len(wide)} -> {len(kept)}; borrowers with no row: {sorted(countries - set(kept['iso3']))}")
    for col in ["exports_to_china_usd", "imports_from_china_usd"]:
        print(f"  {col}: {kept[col].isna().sum()} null")


def transform_sql(kept, sql_col):
    return {t: kept[cols].reset_index(drop=True) for t, cols in sql_col.items()}


######## checks before insert ########

def pre_check_sql_insert(inserts, pk, countries):
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK")
        _check(set(df["iso3"]) <= countries, f"{table}: iso3 not in country")
        num = df.drop(columns=cols)
        _check((num.fillna(0) >= 0).all().all(), f"{table}: negative trade value")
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
    bad = set(inserts["trade_china"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, snapshot):
    return pd.DataFrame([{"source": "imf_imts", "as_of_date": date.fromtimestamp(os.path.getmtime(snapshot)),
                          "source_file": snapshot, "row_count": len(inserts["trade_china"])}])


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
