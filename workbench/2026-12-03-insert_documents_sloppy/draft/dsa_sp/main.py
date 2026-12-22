"""IMF DSA risk rating + S&P sovereign rating -> credit_lookup, dsa_credit (wb_proj_doc_slop).
Adapted from wb_cn_lending_old/attempt0/november_check/attempt1/sql_insert_scripts/insert_dsa_credit.py.
NOT YET RUN: both source files are missing on this machine (2026-12-03). Untested against real files.
Stores raw values only; carry_forward.py fills from the previous non-null year at export time.
Run:  py -3.14 main.py   (from this folder)
"""
import os
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
load_dotenv(f"{ROOT}.env")
DSA_PATH = f"{ROOT}dataset/import/manual/debt_data_portal_datasets.xls"
RATING_PATH = f"{ROOT}dataset/import/manual/ratings.xlsx"   # commercial, gitignored
DSA_SHEET = "IMF risk analysis of countries"

# DSA source = Debt Justice debt data portal export. It is NOT ratings.xlsx (no S&P/Moody's/Fitch).
if not os.path.exists(DSA_PATH):
    sys.exit(f"download first: {DSA_PATH}")
HAVE_RATING = os.path.exists(RATING_PATH)
if not HAVE_RATING:
    print(f"  WARNING: {RATING_PATH} missing -> loading DSA only, S&P skipped "
          "(need your S&P/Moody's/Fitch file, sheet 'Hoja1')")


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)
    print(f"  ok: {msg.split(':')[0]}")


engine = create_engine(os.getenv("SQL_CON_SLOP"))
if engine.url.database != "wb_proj_doc_slop":
    sys.exit("refusing: sloppy workbench writes to wb_proj_doc_slop only")

print("0: create tables")
body = Path(__file__).with_name("dsa_credit.sql").read_text()
body = re.sub(r"(?im)^\s*USE\s+\w+\s*;", "", re.sub(r"(?m)--.*$", "", body))
with engine.begin() as con:
    for stmt in [s for s in body.split(";") if s.strip()]:
        con.execute(text(stmt))

print("1: read")
dsa = pd.read_excel(DSA_PATH, sheet_name=DSA_SHEET)
settings = pd.read_excel(DSA_PATH, sheet_name="Portal Settings and Text Data")
DSA_AS_OF = pd.to_datetime(settings.set_index("Description").loc["Last updated date", "Value"]).date()
print(f"  DSA portal last updated {DSA_AS_OF}; years {dsa.columns[1]}-{dsa.columns[-1]}")
if HAVE_RATING:
    # one sheet "Hoja1": cols A-F = dyadic ratings (iso3_o, iso3num_o, iso3_d, iso3num_d, year, rating);
    # cols H-K = lookup (rating id 1 = AAA ... 22 = D; header row is the sheet's 2nd row)
    h = pd.read_excel(RATING_PATH, sheet_name="Hoja1")
    rate = h.iloc[:, :6]
    lookup = h.iloc[1:, 7:11].dropna(how="all")
    lookup.columns = ["credit_id", "s_p", "moody", "fitch"]
    lookup["credit_id"] = lookup["credit_id"].astype(int)
    _check(lookup["credit_id"].tolist() == list(range(1, 23)), "rating lookup is not ids 1-22")
    _check(not (rate.dropna(subset=["rating"]).groupby(["iso3_d", "year"])["rating"].nunique() > 1).any(),
           "rating differs by origin within a destination-year")
with engine.connect() as con:
    names = pd.read_sql(text("SELECT iso3, countryshortname FROM country_alternate"), con)
    iso = set(pd.read_sql(text("SELECT iso3 FROM country"), con)["iso3"])

print("2: DSA country name -> iso3, wide -> long")
unmatched = sorted(set(dsa["Country"]) - set(names["countryshortname"]))
print(f"  info: {len(unmatched)} DSA names not in country_alternate (dropped): {unmatched[:15]}")
dsa = (dsa.merge(names, left_on="Country", right_on="countryshortname", how="inner")
       .drop(columns=["Country", "countryshortname"])
       .melt(id_vars=["iso3"], var_name="year", value_name="dsa").dropna(subset=["dsa"]))
dsa["year"] = dsa["year"].astype(int)

print("3: S&P per (iso3, year)")
if HAVE_RATING:
    # dyadic table: the rating depends only on the rated country (iso3_d) and year
    credit = (rate.dropna(subset=["rating"]).groupby(["iso3_d", "year"], as_index=False)["rating"].first()
              .rename(columns={"iso3_d": "iso3", "rating": "credit_id"}))
    credit = credit[credit["iso3"].isin(iso)]
    credit["credit_id"] = credit["credit_id"].astype(int)
else:
    credit = pd.DataFrame({"iso3": pd.Series(dtype=str), "year": pd.Series(dtype=int),
                           "credit_id": pd.Series(dtype="Int64")})

# outer: DSA covers LIC-DSF countries only, ratings cover market-access countries
out = dsa.merge(credit, on=["iso3", "year"], how="outer")
out["credit_id"] = out["credit_id"].astype("Int64")

print("4: check")
_check(not out.duplicated(["iso3", "year"]).any(), "duplicate iso3-year")
_check(out["iso3"].isin(iso).all(), "iso3 not in country")
if HAVE_RATING:
    _check(out["credit_id"].dropna().isin(lookup["credit_id"]).all(), "credit_id not in lookup")
print(f"  info: {len(out)} rows; dsa non-null {out['dsa'].notna().sum()}, "
      f"credit non-null {out['credit_id'].notna().sum()}, years {out['year'].min()}-{out['year'].max()}")

print("5: insert")
log = [{"source": "imf_dsa", "as_of_date": DSA_AS_OF,
        "source_file": f"{DSA_PATH}#{DSA_SHEET}", "row_count": int(out["dsa"].notna().sum())}]
if HAVE_RATING:
    log.append({"source": "sp_rating", "as_of_date": date.fromtimestamp(os.path.getmtime(RATING_PATH)),
                "source_file": RATING_PATH, "row_count": int(out["credit_id"].notna().sum())})
log = pd.DataFrame(log)
with engine.begin() as con:
    con.execute(text("DELETE FROM dsa_credit"))
    con.execute(text("DELETE FROM credit_lookup"))
    if HAVE_RATING:
        lookup[["credit_id", "s_p", "moody", "fitch"]].to_sql("credit_lookup", con=con, if_exists="append", index=False)
    out.to_sql("dsa_credit", con=con, if_exists="append", index=False)
    log.to_sql("load_log", con=con, if_exists="append", index=False)
print("done")
