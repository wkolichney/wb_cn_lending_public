"""'Potential Projects' table for the 12/14/2026 update: cumulative from n = 2,812
(PID any + ESF, R controls as today), regression5, prep-time model.

DAC ODA eligibility is INFERRED from the DAC data (official OECD recipient list not on this machine):
  null DAC for a real country -> 0 + not_oda_eligible = 1   (graduated / never on the list)
  except a gap with DAC values both before and after in that country -> stays null (real hole)
  WB regions / aggregates stay null.
Run:  py -3.14 doc_table.py   (from this folder)
"""
import contextlib
import io

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    import recovery_report as rr
rs = rr.rs
n = lambda d, c: len(rs.model_sample(d, "prep", c))

raw7, _ = rr.fill_pid(rr.raw0, rr.PID_ANY)
reg = rs.build_reg_df(raw7, env="combined")

# DAC country-year panel from regression5 rows
r = rr.raw0.assign(year=pd.to_datetime(rr.raw0["boardapprovaldate"]).dt.year)
panel = r.groupby(["iso3", "year"])["dac_oda_received"].first().reset_index()
yrs = panel.dropna(subset=["dac_oda_received"]).groupby("iso3")["year"].agg(["min", "max"])


def dac_status(iso3, year):
    if pd.isna(iso3) or iso3 in rs.WB_AGGREGATES:
        return "region"
    if iso3 not in yrs.index:
        return "never_in_dac"
    lo, hi = yrs.loc[iso3, "min"], yrs.loc[iso3, "max"]
    return "hole" if lo < year < hi else ("after_last" if year > hi else "before_first")


rows = []
def rec(label, k):
    rows.append((label, k, k - rows[-1][1] if rows else 0))

d, c = rr.apply_controls(reg, 0); rec("start: PID any + ESF (11/16 edits)", n(d, c))
d, c = rr.apply_controls(reg, 2); rec("V-Dem replaces polity2", n(d, c))
d, c = rr.apply_controls(reg, 3); rec("WDI oil and gas rents", n(d, c))

d, c = rr.apply_controls(reg, 5)      # step 5 = V-Dem + WDI + DAC no-fill + S&P/DSA dummies
# DAC eligibility instead of plain no-fill
st = [dac_status(i, y) for i, y in zip(d["wb_iso3"], d["approval_year"])]
d["dac_status"] = np.where(d["dac_oda_received"].notna(), "has_value", st)
fill0 = d["dac_status"].isin(["never_in_dac", "after_last", "before_first"])
d["not_oda_eligible"] = fill0.astype(int)
dac = d["dac_oda_received"].where(~fill0, 0.0)
d["dac_oda_log"] = np.arcsinh(dac)   # asinh: defined for 0 and negative net ODA
# At the DAC row, S&P/DSA are still zero-filled as R does today; that keeps exactly the same rows
# as the dummies, so the row count is the same and the S&P/DSA row shows 0 change.
rec("DAC ODA eligibility (0 + flag) + asinh", n(d, c))
rec("Forward fill S&P and DSA, dummy variables", n(d, c))
dac_vals = dac.values

w = (pd.read_sql("SELECT iso3, year, indicator_code, value FROM wdi_indicator", rr.eng)
     .pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index())
w["bop"] = (w["BX.GSR.GNFS.CD"] + w["BM.GSR.GNFS.CD"]) / w["NY.GDP.MKTP.CD"] * 100
d = d.merge(w[["iso3", "year", "NE.TRD.GNFS.ZS", "bop"]].rename(columns={"iso3": "_i", "year": "_y"}),
            left_on=["wb_iso3", "approval_year"], right_on=["_i", "_y"], how="left")
d["trade_pct_gdp"] = d["trade_pct_gdp"].fillna(d["NE.TRD.GNFS.ZS"]).fillna(d["bop"])
rec("Construct trade % of GDP (WDI re-pull, then BoP)", n(d, c))


out = pd.DataFrame(rows, columns=["edit", "total projects kept", "change"])
print(out.to_string(index=False))

base = d[d["log_prep_time"].notna() & d["env_risk_num"].notna()]
print("\nDAC status at control stage:", base["dac_status"].value_counts().to_dict())
print("filled 0 (not ODA-eligible), top countries:",
      base[base["not_oda_eligible"] == 1]["wb_iso3"].value_counts().head(10).to_dict())
print("still null (real holes):", base[base["dac_status"] == "hole"]["wb_iso3"].value_counts().head(8).to_dict())
