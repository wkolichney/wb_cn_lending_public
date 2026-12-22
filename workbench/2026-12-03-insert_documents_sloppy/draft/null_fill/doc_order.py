"""Projects recovered in the order of the 12/14/2026 update document (cumulative). Prep-time model."""
import contextlib, io
import numpy as np
import pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import recovery_report as rr
rs = rr.rs
w = (pd.read_sql("SELECT iso3, year, indicator_code, value FROM wdi_indicator", rr.eng)
     .pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index())
w["bop"] = (w["BX.GSR.GNFS.CD"] + w["BM.GSR.GNFS.CD"]) / w["NY.GDP.MKTP.CD"] * 100
W = w[["iso3", "year", "NE.TRD.GNFS.ZS", "bop"]].rename(columns={"iso3": "_i", "year": "_y"})
n = lambda d, c: len(rs.model_sample(d, "prep", c))
rows = []
def rec(label, k): rows.append((label, k, k - (rows[-1][1] if rows else k), k - (rows[0][1] if rows else k)))

rec("R today (regression5)", n(*rr.apply_controls(rs.build_reg_df(rr.raw0), 0)))
raw7, _ = rr.fill_pid(rr.raw0, rr.PID_ANY)
rec("1. Allow other PID types", n(*rr.apply_controls(rs.build_reg_df(raw7), 0)))
reg = rs.build_reg_df(raw7, env="combined")
rec("2. + Safeguards + ESF", n(*rr.apply_controls(reg, 0)))
rec("3. + V-Dem replaces polity2", n(*rr.apply_controls(reg, 2)))
rec("4. + WDI oil/gas rents", n(*rr.apply_controls(reg, 3)))
d, c = rr.apply_controls(reg, 4); rec("5. + remove DAC zero-fill", n(d, c))
d, c = rr.apply_controls(reg, 5)
d["sp_rating_num"] = d["sp_new"].map(rs.SP_MAP)                          # forward fill only:
d["dsa_*"] = np.where(d["dsa_new"].notna(), 1.0, np.nan)                 # remaining nulls drop
c6 = c + ["sp_rating_num", "dsa_*"]
rec("6. + forward-fill S&P and DSA (no dummies)", n(d, c6))
d = d.merge(W, left_on=["wb_iso3", "approval_year"], right_on=["_i", "_y"], how="left")
d["trade_pct_gdp"] = d["trade_pct_gdp"].fillna(d["NE.TRD.GNFS.ZS"])
rec("7. + re-pulled WDI trade % GDP", n(d, c6))
rec("OPTION A. + S&P/DSA dummies", n(d, c))
d["trade_pct_gdp"] = d["trade_pct_gdp"].fillna(d["bop"])
rec("OPTION B. + constructed trade (BoP)", n(d, c))

# DAC detail on the final row set
dd = d[d["log_prep_time"].notna() & d["env_risk_num"].notna()]
neg = dd["dac_oda_received"] < -1
rows_dac = (int(dd["dac_oda_received"].isna().sum()), int(neg.sum()),
            dd.loc[dd["dac_oda_received"].isna(), "wb_iso3"].value_counts().head(8).to_dict(),
            dd.loc[neg, "wb_iso3"].value_counts().head(8).to_dict())
d2 = d.copy(); d2["dac_oda_log"] = np.arcsinh(d2["dac_oda_received"])
k_asinh = n(d2, c)

out = pd.DataFrame(rows, columns=["step", "projects", "vs previous", "vs R today"])
print(out.to_string(index=False))
print(f"\nDAC (control stage, after option B): null {rows_dac[0]} {rows_dac[2]}")
print(f"DAC net ODA < -1 -> log(x+1) = NaN: {rows_dac[1]} {rows_dac[3]}")
print(f"asinh(ODA) instead of log(x+1): {k_asinh} projects (vs {rows[-1][1]})")
