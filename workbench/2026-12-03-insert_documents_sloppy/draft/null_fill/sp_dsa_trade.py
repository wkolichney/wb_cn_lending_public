"""S&P / DSA null breakdown (never rated vs before first rating vs gap), back-fill vs dummies,
and a step-by-step constructed trade % GDP. Base: the full approved path from
recovery_report.py step 8 (PID any + ESF + V-Dem + WDI rents + DAC no-fill + DSA/S&P dummies).
Run:  py -3.14 sp_dsa_trade.py   (from this folder)
"""
import contextlib
import io

import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    import recovery_report as rr
rs = rr.rs

d, ctrls = rr.d8.copy(), rr.c
base = d[d["log_prep_time"].notna() & d["env_risk_num"].notna()].copy()
n_today = len(rs.model_sample(d, "prep", ctrls))
print(f"base: {len(base)} projects reach the control stage; {n_today} in the regression (full approved path)\n")

# ── 1. S&P / DSA: why null ────────────────────────────────────────────────────
raw = rr.dc.copy()
for col, label, src_years in [("sp", "S&P", (2005, 2023)), ("dsa", "DSA", (2007, 2026))]:
    have = raw.dropna(subset=[col])
    first = have.groupby("iso3")["year"].min()
    null = base[base[f"{col}_new"].isna()]
    never = ~null["wb_iso3"].isin(first.index)
    before_first = ~never & (null["approval_year"] < null["wb_iso3"].map(first))
    gap = ~never & ~before_first
    print(f"{label} (source years {src_years[0]}-{src_years[1]}): {len(null)} of {len(base)} projects null")
    print(f"  country never rated/assessed: {never.sum()} projects, {null.loc[never, 'wb_iso3'].nunique()} countries "
          f"(top: {null.loc[never, 'wb_iso3'].value_counts().head(6).to_dict()})")
    print(f"  before the country's first rating: {before_first.sum()} projects "
          f"(approval years: {null.loc[before_first, 'approval_year'].value_counts().sort_index().to_dict()})")
    print(f"  other gap after a rating (carry-forward already applied): {gap.sum()}")

    # back-fill: also take the NEXT rating when no earlier one exists
    bf = (rr.grid.merge(raw[["iso3", "year", col]], on=["iso3", "year"], how="left")
          .sort_values(["iso3", "year"]))
    bf[col] = bf.groupby("iso3")[col].ffill()
    bf[col] = bf.groupby("iso3")[col].bfill()
    m = base.merge(bf.rename(columns={col: f"{col}_bf"}), left_on=["wb_iso3", "approval_year"],
                   right_on=["iso3", "year"], how="left")
    print(f"  + back-fill would fill {int(m[f'{col}_bf'].notna().sum() - base[f'{col}_new'].notna().sum())} more; "
          f"still null (never rated): {int(m[f'{col}_bf'].isna().sum())}\n")

# projects in the regression under each S&P/DSA approach (everything else = full path)
def n_with(sp, dsa):
    x = d.copy(); extra = []
    if sp is not None:
        x["sp_chk"] = sp; extra.append("sp_chk")
    if dsa is not None:
        x["dsa_chk"] = dsa; extra.append("dsa_chk")
    return len(rs.model_sample(x, "prep", ctrls + extra))

def bf_series(col):
    bf = (rr.grid.merge(raw[["iso3", "year", col]], on=["iso3", "year"], how="left").sort_values(["iso3", "year"]))
    bf[col] = bf.groupby("iso3")[col].ffill(); bf[col] = bf.groupby("iso3")[col].bfill()
    bf = bf.rename(columns={"iso3": "_i", "year": "_y", col: "_bf"})
    return d.merge(bf, left_on=["wb_iso3", "approval_year"], right_on=["_i", "_y"], how="left")["_bf"].values

print("projects in the regression, by S&P/DSA approach:")
print(f"  dummies (sp_unrated, dsa_not_assessed) + carry-forward : {n_with(None, None)}")
print(f"  carry-forward only, drop the rest                      : {n_with(d['sp_new'].values, d['dsa_new'].values)}")
print(f"  carry-forward + back-fill, drop the rest               : {n_with(bf_series('sp'), bf_series('dsa'))}\n")

# ── 2. trade % GDP: step by step ──────────────────────────────────────────────
w = (pd.read_sql("SELECT iso3, year, indicator_code, value FROM wdi_indicator", rr.eng)
     .pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index())
w["t1_wdi_new"] = w["NE.TRD.GNFS.ZS"]
w["t2_exp_imp_pct"] = w["NE.EXP.GNFS.ZS"] + w["NE.IMP.GNFS.ZS"]
w["t3_exp_imp_usd"] = (w["NE.EXP.GNFS.CD"] + w["NE.IMP.GNFS.CD"]) / w["NY.GDP.MKTP.CD"] * 100
w["t4_bop"] = (w["BX.GSR.GNFS.CD"] + w["BM.GSR.GNFS.CD"]) / w["NY.GDP.MKTP.CD"] * 100
both = w.dropna(subset=["t1_wdi_new", "t4_bop"])
print(f"check BoP vs WDI trade where both exist (n={len(both)}): corr {both['t1_wdi_new'].corr(both['t4_bop']):.3f}, "
      f"median abs diff {((both['t4_bop'] - both['t1_wdi_new']).abs()).median():.1f} pp")

x = d.merge(w[["iso3", "year", "t1_wdi_new", "t2_exp_imp_pct", "t3_exp_imp_usd", "t4_bop"]],
            left_on=["wb_iso3", "approval_year"], right_on=["iso3", "year"], how="left")
trade = x["trade_pct_gdp"].copy()
bx = x[x["log_prep_time"].notna() & x["env_risk_num"].notna()]
print(f"\ntrade null at control stage, regression5 value: {int(bx['trade_pct_gdp'].isna().sum())} projects; "
      f"in the regression: {len(rs.model_sample(x, 'prep', ctrls))}")
for tier, label in [("t1_wdi_new", "+ WDI NE.TRD.GNFS.ZS, 2026 vintage"),
                    ("t2_exp_imp_pct", "+ exports % GDP + imports % GDP"),
                    ("t3_exp_imp_usd", "+ (exports + imports US$) / GDP US$"),
                    ("t4_bop", "+ BoP exports + imports / GDP US$")]:
    trade = trade.fillna(x[tier])
    x["trade_pct_gdp"] = trade
    bx = x[x["log_prep_time"].notna() & x["env_risk_num"].notna()]
    print(f"  {label:42s} trade null {int(bx['trade_pct_gdp'].isna().sum()):4d} | "
          f"in regression {len(rs.model_sample(x, 'prep', ctrls))}")
still = bx[bx["trade_pct_gdp"].isna()]
print(f"  still null: {still['wb_iso3'].value_counts().head(8).to_dict()}")
