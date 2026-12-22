# R code change plan (r_code/original/world_bank_bartik_rolling_LEAN.R)

Priority: P1 = changes results, P2 = correctness/naming, P3 = nice to have.

| # | pri | change | why | source |
|---|---|---|---|---|
| 1 | P1 | Remove bad null fills (see step 5 list below) | zero-fill invents data | step 5 |
| 2 | P1 | Oil/gas: use WDI rents `NY.GDP.PETR.RT.ZS`, `NY.GDP.NGAS.RT.ZS` (in `wdi_indicator`) instead of Ross-Mahdavi | Ross-Mahdavi ends 2014; R zero-fills 2015+ | user 2026-12-03 |
| 3 | P1 | S&P + DSA: previous non-null year (`dsa_sp/carry_forward.py`), not zero-fill | user decision 2026-12-03 | user |
| 4 | P1 | `polity2` -> V-Dem `v2x_polyarchy` | +1,516 regression5 projects, 0 lost | step 3.5 |
| 5 | P2 | `china_export_pct_gdp`: current-US$ exports / constant-2015 GDP. Use `NY.GDP.MKTP.CD` as denominator | unit mismatch | user: "add to r_code" |
| 6 | P2 | Rename `china_fdi_flow` -> `china_fdi_stock` (IMF CDIS positions are stocks) | misnamed | user 2026-12-03 |
| 7 | P2 | `FX_FILE` path -> `dataset/export/TRESEGCNM052N.csv`; `FILE_PATH` -> new export | files moved | user |
| 8 | P3 | `DT.DOD.DECT.GN.ZS` external debt % GNI: keep NULL for now. Possible recreate: IDS `DT.DOD.DECT.CD` / `NY.GNP.MKTP.CD` gives the same nulls (IDS covers LMICs only); for high-income borrowers would need IMF/QEDS external debt | null for high-income by design | user: "maybe" |

## Step 5: R null fills (null_fill/null_fill.py, regression5, prep-time model, Spec B)

R as-is keeps 2,477 projects at the fixest stage (3,816 have outcome + env category).

| R line | fill | verdict | if fill removed alone |
|---|---|---|---|
| 117, 433-434 | oil/gas NA -> 0 | BAD (source ends 2014) | -363 oil, -470 gas; with WDI rents instead: -1 |
| 117 | china_fdi_flow NA -> 0 | dead: never used after L117 | 0 |
| 419 | dac_oda_received NA -> 0 | BAD | -215 |
| 441-443 | DSA NA -> 0 ("Low") | BAD, but structural | -1,700 |
| 454 | S&P NA -> 0 | BAD, but structural | -2,134 |
| 458 | lendprojectcost NA -> 0 | BAD | 0 (no nulls left in the sample) |
| 491-494 | log_china_fdi_t0/lag3 NA -> 0 | dead: lookup never built, constant 0 | 0; drop from formula |
| 315, 326, 1068, 1088 | China loan amounts/shares NA -> 0 | OK: no loan row = 0 loans | - |
| 145, 470 | sector pct NA -> 0 | OK | - |

Recommended path, each on top of R as-is: V-Dem for polity2 +31 -> WDI rents, no oil/gas fill -1 -> DAC no fill -210.
Final: 2,267 projects (-210 vs today), with no invented values except S&P/DSA.

S&P/DSA: 7,914 of 9,218 null S&P rows are countries NEVER rated in regression5; 1,371 of 6,709 null DSA
rows are countries never assessed. Carry-forward cannot fill those. Removing the fill costs
2,000+ projects. Suggest: keep the rows, add `sp_unrated` / `dsa_not_assessed` dummies (missing-indicator),
carry-forward only within countries that have a rating in some earlier year.

## Found 2026-12-04
| # | pri | change | why |
|---|---|---|---|
| 9 | DONE 2026-12-04 | L443 `dsa == "In distress"` -> `"In debt distress"` (source spelling, also in regression5) | dsa_distress is always 0: 388 regression5 distress projects fall into the "Low" baseline. Same bug in Descriptives.R L1856 |
| 10 | P1 | DSA source loaded: `dsa_credit` in wb_proj_doc_slop (Debt Justice portal, IMF DSA sheet, 2007-2026, as of 2025-05-07). S&P still missing (ratings.xlsx not on this machine) | - |
| 11 | P1 | PID = any of: Project Information Document, Project Information and Integrated Safeguards Data Sheet, Program Information Document. Export needs `pid_any_first_date` / `pid_any_last_date`; R L110, L112, L179 switch to those columns | +397 projects alone; 2,717 total vs 2,477 today (recovery_report.md step 7). User approved 2026-12-04 |
| 12 | P1 | env_risk_num: keep Safeguards A=3, B=2, C=1; where it is missing use ESF `esrc_ovrl_risk_rate` H=3, S=3, M=2, L=1. Export needs `esrc_ovrl_risk_rate` (in `project`, not in regression5). R L404-407: add `is.na(envassesmentcategorycode) & esrc_ovrl_risk_rate %in% c("H","S") ~ 3L`, `"M" ~ 2L`, `"L" ~ 1L`. Also check L410 `high_risk` (A only) | +370 projects on top of #11 -> 3,087. User approved 2026-12-04 |
| 13 | P1 | trade_pct_gdp: NE.TRD.GNFS.ZS, else (BX.GSR.GNFS.CD + BM.GSR.GNFS.CD) / NY.GDP.MKTP.CD * 100, plus a `trade_from_bop` flag. Build in the export | +342 projects (3,087 -> 3,429); BoP vs WDI corr 0.974 |
| 14 | P1 | DSA: add `dsa_not_assessed` as a 4th category next to moderate/high/distress (baseline Low). S&P: `sp_rating_num` = 0 where unrated, plus `sp_unrated` dummy | keeps 3,087 vs 597 if nulls dropped |
| 15 | P2 | `log_oil_prod` / `log_gas_prod` become oil/gas rents % GDP (NY.GDP.PETR.RT.ZS, NY.GDP.NGAS.RT.ZS): rename, no log. Overlaps `resource_rents` (NY.GDP.TOTL.RT.ZS includes oil + gas rents) | construct changed |
