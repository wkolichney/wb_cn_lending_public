"""Step 5: how many projects the R regression keeps/loses when its bad null fills are removed,
and what the replacements (V-Dem, WDI rents, carry-forward S&P/DSA) win back.
Base: regression5 through the Python copy of R's filters (r_sample.py), outcome = prep time, Spec B.
Run:  py -3.14 null_fill.py   (from this folder). Writes null_fill_result.csv.
"""
import os
import sys

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

import r_sample as rs

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dsa_sp"))
from carry_forward import carry_forward  # noqa: E402

load_dotenv("C:/Users/wkolichn/global_china_initiative/wb_cn_lending/.env")
eng = create_engine(os.getenv("SQL_CON_SLOP"))

raw = rs.load_export("reg5")
reg = rs.build_reg_df(raw)
for c in ("dsa", "sp_rating", "oil_prod", "gas_prod", "dac_oda_received", "lendprojectcost"):
    reg[c] = raw.loc[reg.index, c]          # raw (unfilled) source columns

# drop-type controls as R has them today
BASE = list(rs.DROP_CONTROLS)

# R's bad fills: control column -> rule that makes it NA where the source was NA
UNFILL = {
    "log_lendprojectcost": lambda d: d["log_lendprojectcost"].where(d["lendprojectcost"].notna()),
    "dac_oda_log":         lambda d: d["dac_oda_log"].where(d["dac_oda_received"].notna()),
    "log_oil_prod":        lambda d: d["log_oil_prod"].where(d["oil_prod"].notna()),
    "log_gas_prod":        lambda d: d["log_gas_prod"].where(d["gas_prod"].notna()),
    "dsa_*":               lambda d: d["dsa"].where(d["dsa"].notna()).notna().astype(float).where(d["dsa"].notna()),
    "sp_rating_num":       lambda d: d["sp_rating_num"].where(d["sp_rating"].notna()),
}


def n(d, controls):
    return len(rs.model_sample(d, "prep", controls))


rows = []
base_n = n(reg, BASE)
rows.append(("R as-is (all fills kept)", base_n, 0))

# 1. each bad fill removed alone
for ctrl, f in UNFILL.items():
    d = reg.copy(); d[ctrl] = f(d)
    k = n(d, BASE + [ctrl]); rows.append((f"remove fill: {ctrl}", k, k - base_n))

# 2. all bad fills removed
d_all = reg.copy()
for ctrl, f in UNFILL.items():
    d_all[ctrl] = f(d_all)
all_ctrl = BASE + list(UNFILL)
k_all = n(d_all, all_ctrl); rows.append(("remove ALL bad fills", k_all, k_all - base_n))

# 3. replacements, applied on top of 'remove ALL'
dem = pd.read_sql("SELECT iso3, year, v2x_polyarchy FROM democracy", eng)
wdi = (pd.read_sql("SELECT iso3, year, indicator_code, value FROM wdi_indicator "
                   "WHERE indicator_code IN ('NY.GDP.PETR.RT.ZS','NY.GDP.NGAS.RT.ZS')", eng)
       .pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index())
key = dict(left_on=["wb_iso3", "approval_year"], right_on=["iso3", "year"], how="left")

d = d_all.reset_index()
d = d.merge(dem.rename(columns={"iso3": "_i", "year": "_y"}), left_on=["wb_iso3", "approval_year"],
            right_on=["_i", "_y"], how="left").drop(columns=["_i", "_y"])
d["polity2"] = d["v2x_polyarchy"]                       # V-Dem replaces polity2
k = n(d, all_ctrl); rows.append(("+ V-Dem instead of polity2", k, k - base_n))

d = d.merge(wdi.rename(columns={"iso3": "_i", "year": "_y"}), left_on=["wb_iso3", "approval_year"],
            right_on=["_i", "_y"], how="left").drop(columns=["_i", "_y"])
d["log_oil_prod"] = d["NY.GDP.PETR.RT.ZS"]               # WDI rents replace Ross-Mahdavi
d["log_gas_prod"] = d["NY.GDP.NGAS.RT.ZS"]
k = n(d, all_ctrl); rows.append(("+ WDI oil/gas rents instead of Ross-Mahdavi", k, k - base_n))

# carry-forward S&P/DSA. APPROXIMATE: country-years rebuilt from regression5 rows (only years
# with a project exist), not from the dsa_credit table (source files not on this machine yet).
cy = (raw.assign(year=pd.to_datetime(raw["boardapprovaldate"]).dt.year)
      .groupby(["iso3", "year"], as_index=False)[["dsa", "sp_rating"]].first())
cy = carry_forward(cy, ["dsa", "sp_rating"])
d = d.drop(columns=["dsa", "sp_rating"]).merge(
    cy[["iso3", "year", "dsa", "sp_rating"]].rename(columns={"iso3": "_i", "year": "_y"}),
    left_on=["wb_iso3", "approval_year"], right_on=["_i", "_y"], how="left").drop(columns=["_i", "_y"])
d["dsa_*"] = d["dsa"].notna().astype(float).where(d["dsa"].notna())
d["sp_rating_num"] = d["sp_rating"].map(rs.SP_MAP)
k = n(d, all_ctrl); rows.append(("+ S&P/DSA carry-forward (approx.)", k, k - base_n))

# 4. recommended path, each step on top of R as-is (S&P/DSA keep their rows via a
#    "not rated / not assessed" indicator instead of a silent 0, so no rows change there)
r = reg.reset_index()
r = r.merge(dem, **key).drop(columns=["iso3_y", "year"], errors="ignore").rename(columns={"iso3_x": "iso3"})
r["polity2"] = r["v2x_polyarchy"]
k = n(r, BASE); rows.append(("[path] R as-is + V-Dem", k, k - base_n))
r = r.merge(wdi, **key).drop(columns=["iso3_y", "year"], errors="ignore").rename(columns={"iso3_x": "iso3"})
r["log_oil_prod"] = r["NY.GDP.PETR.RT.ZS"]; r["log_gas_prod"] = r["NY.GDP.NGAS.RT.ZS"]
k = n(r, BASE + ["log_oil_prod", "log_gas_prod"])
rows.append(("[path] + WDI rents, no zero-fill", k, k - base_n))
r["dac_oda_log"] = UNFILL["dac_oda_log"](r)
k = n(r, BASE + ["log_oil_prod", "log_gas_prod"])
rows.append(("[path] + DAC ODA no zero-fill", k, k - base_n))

# how structural are the S&P / DSA nulls? (country never has a value in regression5)
ever_sp = raw.groupby("iso3")["sp_rating"].transform(lambda s: s.notna().any()).fillna(False).astype(bool)
ever_dsa = raw.groupby("iso3")["dsa"].transform(lambda s: s.notna().any()).fillna(False).astype(bool)
print(f"S&P null rows: {raw['sp_rating'].isna().sum()}, of which country never rated: "
      f"{(raw['sp_rating'].isna() & ~ever_sp).sum()}")
print(f"DSA null rows: {raw['dsa'].isna().sum()}, of which country never assessed: "
      f"{(raw['dsa'].isna() & ~ever_dsa).sum()}\n")

out = pd.DataFrame(rows, columns=["scenario", "projects_in_regression", "vs_R_as_is"])
out.to_csv(os.path.join(os.path.dirname(__file__), "null_fill_result.csv"), index=False)
print(out.to_string(index=False))

# what still blocks rows in the final scenario
nulls = rs.model_sample(d.assign(_ok=1), "prep", []).copy()
base_rows = d[d[rs.OUTCOMES["prep"]].notna() & d["env_risk_num"].notna()]
print("\nrows with outcome+env:", len(base_rows))
print("top null controls in final scenario:")
print(base_rows[all_ctrl].isna().sum().sort_values(ascending=False).head(8).to_string())
