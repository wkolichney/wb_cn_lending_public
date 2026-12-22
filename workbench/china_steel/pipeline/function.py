import json
import os

import pandas as pd
import requests
from sqlalchemy import inspect, text


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


######## read ########

def read_raw(url, snapshot, fresh_pull):
    """Saved JSON snapshot, or one API call (saved for next time)."""
    if os.path.exists(snapshot) and not fresh_pull:
        print(f"  reading snapshot {snapshot}")
        with open(snapshot, encoding="utf-8") as fh:
            return json.load(fh)
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    body = r.json()
    os.makedirs(os.path.dirname(snapshot), exist_ok=True)
    with open(snapshot, "w", encoding="utf-8") as fh:
        json.dump(body, fh)
    return body


def post_check_read(body, expected_unit, expected_col):
    """Unit is what we think it is, columns are there."""
    meta = body["data"]
    _check(meta.get("unit") == expected_unit, f"unit changed: {meta.get('unit')!r}")
    records = pd.DataFrame(meta["data"])
    missing = set(expected_col) - set(records.columns)
    _check(not missing, f"steel API is missing columns: {missing}")
    print(f"  {len(records)} rows, source says: {meta.get('source')}, unit: {meta.get('unit')}")
    return records


######## transform ########

def to_numeric(records, rename):
    """API sends every number as a string."""
    df = records[list(rename)].rename(columns=rename)
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="raise")
    df["year"] = df["year"].astype(int)
    return df.sort_values("year").reset_index(drop=True)


def post_check_numeric(df, china_range):
    _check(df.notna().all().all(), "nulls after converting steel to numbers")
    _check(df["china_steel_mt"].between(*china_range).all(),
           f"china steel outside {china_range} Mt: check the unit")
    _check((df["china_steel_mt"] <= df["world_steel_mt"]).all(), "China above world total")
    gaps = sorted(set(range(df["year"].min(), df["year"].max() + 1)) - set(df["year"]))
    _check(not gaps, f"missing years: {gaps}")
    print(f"  {df['year'].min()}-{df['year'].max()}, no gaps, no nulls")


def steel_wide_for_export(df, year_min):
    """For the export only: one column per year, the SAME value on every project row.
    Build it as a 1-row frame and broadcast with a cross join. Never .ffill() the
    project frame (that is the attempt0 bug: it filled every null in the dataset)."""
    wide = (df[df["year"] >= year_min]
            .set_index("year")["china_steel_mt"]
            .rename(lambda y: f"china_steel{y}")
            .to_frame().T.reset_index(drop=True))
    return wide


def post_check_wide_broadcast(wide):
    """Prove the broadcast touches only steel columns: a toy project frame with a null
    keeps its null after the cross join."""
    toy = pd.DataFrame({"project_id": ["P1", "P2", "P3"], "pid_date": ["2010-01-01", None, "2012-01-01"]})
    out = toy.merge(wide, how="cross")
    _check(len(out) == len(toy), "cross join changed row count")
    _check(out["pid_date"].isna().sum() == 1, "broadcast filled a non-steel null")
    _check(out[wide.columns].notna().all().all(), "steel column has nulls after broadcast")
    print(f"  wide steel: {wide.shape[1]} columns; toy test kept its 1 null")


######## checks before insert ########

def transform_sql(df, sql_col):
    return {t: df[cols].copy() for t, cols in sql_col.items()}


def pre_check_sql_insert(inserts, pk):
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK")
        print(f"  {table}: {len(df)} rows ready")


def write_out(inserts, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for table, df in inserts.items():
        df.to_csv(os.path.join(out_dir, f"{table}.csv"), index=False)
    print(f"  wrote {list(inserts)} to {out_dir}")


######## insert ########

def build_load_log(inserts, body, snapshot):
    last = body["data"].get("meta", {}).get("lastUpdated")
    as_of = pd.to_datetime(last).date() if last else pd.Timestamp(os.path.getmtime(snapshot), unit="s").date()
    return pd.DataFrame([{"source": "china_steel", "as_of_date": as_of,
                          "source_file": snapshot, "row_count": len(inserts["china_steel"])}])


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
