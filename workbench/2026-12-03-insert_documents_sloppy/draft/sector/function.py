import os
import re
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import inspect, text


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)
    print(f"  ok: {msg.split(':')[0]}")


def run_create(engine, sql_dir):
    """Run the CREATE TABLE scripts against the engine's own db (the USE line is skipped,
    so the file's db name can't send it to the wrong database)."""
    with engine.begin() as con:
        for f in sorted(Path(sql_dir).glob("*.sql"), key=lambda p: p.name != "sector_infra.sql"):
            body = re.sub(r"(?m)--.*$", "", f.read_text())          # comments may hold ';'
            body = re.sub(r"(?im)^\s*USE\s+\w+\s*;", "", body)
            for stmt in [s for s in body.split(";") if s.strip()]:
                con.execute(text(stmt))


def read_sector(path, option, col_map, as_of_pattern):
    header = pd.read_excel(path, sheet_name=option["sheet_name"], header=None, nrows=1).iat[0, 0]
    as_of = datetime.strptime(re.search(as_of_pattern, header).group(1), "%m/%d/%Y").date()
    df = pd.read_excel(path, **option)
    _check(set(col_map) <= set(df.columns), f"Sectors sheet missing columns: {set(col_map) - set(df.columns)}")
    return df.rename(columns=col_map)[list(col_map.values())], as_of


def build_sector_infra(original, added):
    rows = []
    for source, mapping in [("original", original), ("added", added)]:
        for condensed, (names, infra) in mapping.items():
            rows += [{"major_sector_name": n, "condensed_sector": condensed,
                      "is_infra": bool(infra), "source": source} for n in names]
    df = pd.DataFrame(rows)
    _check(df["major_sector_name"].is_unique, f"major sector mapped twice: "
           f"{df.loc[df['major_sector_name'].duplicated(), 'major_sector_name'].tolist()}")
    return df


def build_sector_infra_historic(historic):
    return pd.DataFrame([{"sector_name": n, "condensed_sector": c, "is_infra": bool(i), "basis": b}
                         for n, (c, i, b) in historic.items()])


def pre_check_sector(sector, sector_infra, sector_infra_historic, project_ids):
    _check(sector[["project_id", "major_sector_name", "sector_name"]].notna().all().all(),
           "null in project_id / major_sector_name / sector_name")
    _check(not sector.duplicated(["project_id", "major_sector_name", "sector_name"]).any(),
           "duplicate project x sector rows")
    _check(sector["sector_percent"].between(0, 100).all(), "sector_percent outside 0-100")
    orphan = set(sector["project_id"]) - project_ids
    _check(not orphan, f"project_id not in project table: {len(orphan)} e.g. {sorted(orphan)[:5]}")

    mapped = (sector["major_sector_name"].isin(sector_infra["major_sector_name"])
              | sector["sector_name"].isin(sector_infra_historic["sector_name"]))
    unmapped = sector[~mapped]
    _check(unmapped.empty, f"rows with no is_infra (neither lookup): {len(unmapped)}, "
           f"{unmapped[['major_sector_name', 'sector_name']].drop_duplicates().head(10).values.tolist()}")
    hist = sector["sector_name"].isin(sector_infra_historic["sector_name"])
    print(f"  info: {hist.sum()} rows / {sector.loc[hist, 'project_id'].nunique()} projects use the historic map")
    unused = set(sector_infra_historic["sector_name"]) - set(sector["sector_name"])
    print(f"  info: historic names not in this Excel: {sorted(unused)}")
    unused = set(sector_infra["major_sector_name"]) - set(sector["major_sector_name"])
    print(f"  info: mapped names not in this Excel: {sorted(unused)}")


def read_amount(path, project_ids):
    df = pd.read_csv(path, dtype={"project_id": str})
    for col in ("totalamt", "lendprojectcost"):
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", ""), errors="coerce")
    _check(df["project_id"].is_unique, "project_amount project_id duplicated")
    orphan = set(df["project_id"]) - project_ids
    print(f"  info: {len(orphan)} API projects not in project table (dropped): {sorted(orphan)[:5]}")
    df = df[df["project_id"].isin(project_ids)]
    print(f"  info: {len(df)} rows; totalamt null {df['totalamt'].isna().sum()}, "
          f"lendprojectcost null {df['lendprojectcost'].isna().sum()}; "
          f"project rows with no API row: {len(project_ids - set(df['project_id']))}")
    return df


def sql_insert(engine, inserts, load_log, insert_option):
    """Same pattern as database/insert_sql/country_project: empty, insert, log, one transaction."""
    missing = (set(inserts) | {"load_log"}) - set(inspect(engine).get_table_names())
    _check(not missing, f"tables not in db: {missing}")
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


def file_date(path):
    return date.fromtimestamp(os.path.getmtime(path))
