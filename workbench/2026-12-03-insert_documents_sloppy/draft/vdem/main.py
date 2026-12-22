"""Ticket 3.5: V-Dem v2x_polyarchy -> democracy (wb_proj_doc_slop). Replaces polity2.
V-Dem country_text_id is ISO3 for every country in our `country` table, so no name crosswalk.
Run:  py -3.14 main.py   (from this folder)
"""
import os
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text

ROOT = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
load_dotenv(f"{ROOT}.env")
VDEM_PATH = f"{ROOT}dataset/import/manual/V-Dem-CY-Core-v16_csv/V-Dem-CY-Core-v16.csv"
VDEM_COL = ["country_text_id", "country_name", "year", "v2x_polyarchy",
            "v2x_polyarchy_codelow", "v2x_polyarchy_codehigh", "v2x_polyarchy_sd"]
SQL_COL = ["iso3", "year"] + VDEM_COL[3:]
VDEM_AS_OF = date(2026, 3, 13)  # codebook.pdf "v16 - March 2026"; release PDFs created 2026-03-13


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)
    print(f"  ok: {msg.split(':')[0]}")


engine = create_engine(os.getenv("SQL_CON_SLOP"))
print(f"target db: {engine.url.database}")
if engine.url.database != "wb_proj_doc_slop":
    sys.exit("refusing: sloppy workbench writes to wb_proj_doc_slop only")

print("0: create table")
body = Path(__file__).with_name("democracy.sql").read_text()
body = re.sub(r"(?im)^\s*USE\s+\w+\s*;", "", re.sub(r"(?m)--.*$", "", body))
with engine.begin() as con:
    for stmt in [s for s in body.split(";") if s.strip()]:
        con.execute(text(stmt))

print("1: read")
vdem = pd.read_csv(VDEM_PATH, usecols=VDEM_COL)
with engine.connect() as con:
    country = pd.read_sql(text("SELECT iso3, countryshortname FROM country"), con)
_check(not vdem.duplicated(["country_text_id", "year"]).any(), "V-Dem country-year duplicated")

print("2: keep countries in `country`")
dem = vdem.rename(columns={"country_text_id": "iso3"})
dropped = dem.loc[~dem["iso3"].isin(country["iso3"]), ["iso3", "country_name"]].drop_duplicates()
print(f"  info: {len(dropped)} V-Dem units not in `country` table (dropped): "
      f"{', '.join(dropped['iso3'])}")
dem = dem[dem["iso3"].isin(country["iso3"])][SQL_COL]
no_vdem = country[~country["iso3"].isin(vdem["country_text_id"])]
print(f"  info: {len(no_vdem)} `country` rows with no V-Dem data: {', '.join(no_vdem['iso3'])}")

print("3: check before insert")
_check(dem[["iso3", "year"]].notna().all().all(), "null iso3/year")
_check(dem["v2x_polyarchy"].dropna().between(0, 1).all(), "v2x_polyarchy outside 0-1")
print(f"  info: {len(dem)} rows, {dem['iso3'].nunique()} countries, "
      f"years {dem['year'].min()}-{dem['year'].max()}")

print("4: insert")
log = pd.DataFrame([{"source": "vdem_cy_core_v16", "as_of_date": VDEM_AS_OF,
                     "source_file": VDEM_PATH, "row_count": len(dem)}])
with engine.begin() as con:
    con.execute(text("DELETE FROM democracy"))
    dem.to_sql("democracy", con=con, if_exists="append", index=False)
    log.to_sql("load_log", con=con, if_exists="append", index=False)

print("5: check db")
with engine.connect() as con:
    n = con.execute(text("SELECT COUNT(*) FROM democracy")).scalar()
_check(n == len(dem), f"democracy: sent {len(dem)}, db has {n}")
print("done")
