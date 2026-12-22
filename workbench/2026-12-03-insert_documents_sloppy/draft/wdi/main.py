"""WDI series -> wdi_indicator (wb_proj_doc_slop), long format.
First use: oil + gas rents (% GDP), replacing Ross-Mahdavi oil/gas, which ends in 2014.
Add more series to SERIES and re-run; the script replaces only the series it pulls.
Run:  py -3.14 main.py   (from this folder)
"""
import re
import sys
from datetime import date
from pathlib import Path
import os

import pandas as pd
import wbgapi as wb
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
load_dotenv(f"{ROOT}.env")
SERIES = {
    "NY.GDP.PETR.RT.ZS": "Oil rents (% of GDP)",
    "NY.GDP.NGAS.RT.ZS": "Natural gas rents (% of GDP)",
    # trade % GDP and the pieces to rebuild it where NE.TRD.GNFS.ZS is missing (added 2026-12-04)
    "NE.TRD.GNFS.ZS": "Trade (% of GDP)",
    "NE.EXP.GNFS.ZS": "Exports of goods and services (% of GDP)",
    "NE.IMP.GNFS.ZS": "Imports of goods and services (% of GDP)",
    "NE.EXP.GNFS.CD": "Exports of goods and services (current US$)",
    "NE.IMP.GNFS.CD": "Imports of goods and services (current US$)",
    "NY.GDP.MKTP.CD": "GDP (current US$)",
    "BX.GSR.GNFS.CD": "Exports of goods and services (BoP, current US$)",
    "BM.GSR.GNFS.CD": "Imports of goods and services (BoP, current US$)",
}
YEARS = range(1990, date.today().year + 1)


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)
    print(f"  ok: {msg.split(':')[0]}")


engine = create_engine(os.getenv("SQL_CON_SLOP"))
print(f"target db: {engine.url.database}")
if engine.url.database != "wb_proj_doc_slop":
    sys.exit("refusing: sloppy workbench writes to wb_proj_doc_slop only")

print("0: create table")
body = Path(__file__).with_name("wdi_indicator.sql").read_text()
body = re.sub(r"(?im)^\s*USE\s+\w+\s*;", "", re.sub(r"(?m)--.*$", "", body))
with engine.begin() as con:
    for stmt in [s for s in body.split(";") if s.strip()]:
        con.execute(text(stmt))

print("1: pull")
with engine.connect() as con:
    iso = pd.read_sql(text("SELECT iso3 FROM country"), con)["iso3"].tolist()
wdi_iso = {e["id"] for e in wb.economy.list()}
no_wdi = sorted(set(iso) - wdi_iso)
print(f"  info: {len(no_wdi)} country iso3 not a WDI economy (skipped): {no_wdi}")
raw = wb.data.DataFrame(list(SERIES), [i for i in iso if i in wdi_iso], time=YEARS,
                        numericTimeKeys=True, skipBlanks=True, columns="series")
df = (raw.reset_index().rename(columns={"economy": "iso3", "time": "year"})
      .melt(id_vars=["iso3", "year"], var_name="indicator_code", value_name="value")
      .dropna(subset=["value"]))

print("2: check")
_check(not df.duplicated(["iso3", "year", "indicator_code"]).any(), "duplicate iso3-year-series")
_check(df["iso3"].isin(iso).all(), "iso3 not in country")
for code, g in df.groupby("indicator_code"):
    print(f"  info: {code}: {len(g)} rows, {g['iso3'].nunique()} countries, "
          f"years {g['year'].min()}-{g['year'].max()}, negative {int((g['value'] < 0).sum())}")

print("3: insert")
log = pd.DataFrame([{"source": f"wdi:{code}", "as_of_date": date.today(),
                     "source_file": "wbgapi", "row_count": int((df["indicator_code"] == code).sum())}
                    for code in SERIES])
with engine.begin() as con:
    for code in SERIES:  # replace only the series pulled this run
        con.execute(text("DELETE FROM wdi_indicator WHERE indicator_code = :c"), {"c": code})
    df.to_sql("wdi_indicator", con=con, if_exists="append", index=False)
    log.to_sql("load_log", con=con, if_exists="append", index=False)

print("4: check db")
with engine.connect() as con:
    n = con.execute(text("SELECT COUNT(*) FROM wdi_indicator WHERE indicator_code IN ('"
                         + "','".join(SERIES) + "')")).scalar()
_check(n == len(df), f"wdi_indicator: sent {len(df)}, db has {n}")
print("done")
