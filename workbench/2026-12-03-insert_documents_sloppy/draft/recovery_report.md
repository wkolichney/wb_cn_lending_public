# Null and project recovery report (2026-12-04)

**Base:** regression5, run through the Python copy of R's filters (`null_fill/r_sample.py`).
Prep-time model, Spec B, approval years 2000-2021. "Projects in regression" = rows fixest estimates on.
Replacement data: `wb_proj_doc_slop`. Script: `null_fill/recovery_report.py`; CSVs next to it.

## Projects in the regression, change by change (cumulative)

| # | change | projects | vs R today |
|---|---|---:|---:|
| 0 | R today | 2,477 | 0 |
| 1 | DSA spelling fix (R L443; done) | 2,477 | 0 |
| 2 | V-Dem `v2x_polyarchy` replaces `polity2` | 2,508 | +31 |
| 3 | WDI oil/gas rents replace zero-filled Ross-Mahdavi | 2,476 | -1 |
| 4 | DAC ODA: remove zero-fill | 2,267 | -210 |
| 5 | DSA + S&P: new tables, carry-forward, `sp_unrated` / `dsa_not_assessed` dummies | 2,267 | -210 |
| 6 | PID dates from the new documents file (fills nulls only) | 2,320 | -157 |
| 7 | + PID/ISDS and Program Information Documents count as a PID (approved) | 2,717 | +240 |
| 8 | ESF risk rating where env A/B/C is missing (approved) | **3,087** | **+610** |

Notes on each step:
- **1:** no rows move. 388 regression5 projects in debt distress are now coded as distress instead of falling into the Low baseline.
- **3:** the projects stay in, but their oil/gas values are now real numbers instead of invented zeros.
- **4:** this is the only change that costs projects. 210 drop because their missing ODA is no longer filled with 0.
- **6:** fills 138 missing PID dates.
- **7:** fills 1,635 missing PID dates.
- **8:** user ranking 2026-12-04. Safeguards A=3, B=2, C=1; where that is missing, ESF H=3, S=3, M=2, L=1.

## Null cells recovered

Counted over the 3,816 projects that have an outcome and an env category:

| variable | null before | null after | recovered |
|---|---:|---:|---:|
| democracy: polity2 → V-Dem | 328 | 158 | 170 |
| oil: Ross-Mahdavi → WDI rent | 680 | 38 | 642 |
| gas: Ross-Mahdavi → WDI rent | 820 | 66 | 754 |
| S&P: new data + carry-forward | 3,447 | 1,820 | 1,627 |
| DSA: new data + carry-forward | 2,801 | 2,801 | 0 |

R zero-filled oil, gas, S&P and DSA, so before these changes those "nulls" were invented zeros. Recovered cells are now real values. V-Dem nulls were dropped rows, so its recovered cells bring projects back.

## Why some numbers are small

- **V-Dem (+31 projects, though it fills 170 cells and covers 1,516 more projects in the 2000-2021 sample):** most projects it fixes are still null in another control, such as trade, UN ideal points or external debt.
- **DSA (0):** regression5 already used the same source; I checked, and all 1,015 overlapping values agree. DSA starts in 2007. Most nulls are 2000-2006 (1,297 rows) or come before a country's first assessment, and carry-forward never fills backward. The rows stay in through `dsa_not_assessed`.
- **S&P:** the 1,820 nulls left are countries never rated, or years before their first rating. The rows stay in through `sp_unrated`.

## Not recoverable

- **14,661 project IDs that have documents but no `project` row:** 0 found in the WB projects API. The documents are mostly reports, working papers and briefs.
- **Democracy, 158 cells left:** small island states that V-Dem does not cover, plus WB regions (AFW, AFE, WLD), which have no country-year controls at all.

## Caveats

- These are estimates on regression5. The new export will move the numbers somewhat.
- I only reproduced the prep-time outcome. Implementation and total time have different samples.
- Step 6/7 PID dates come from the 2026-12-03 documents pull, matched on the P-code in `projn`. Existing regression5 dates are not overwritten.

## S&P / DSA in detail (null_fill/sp_dsa_trade.py, full approved path: 5,052 projects reach the control stage)

| | S&P (source 2005-2023) | DSA (source 2007-2026) |
|---|---:|---:|
| projects null after carry-forward | 2,285 | 3,366 |
| country never rated / assessed | 1,039 (48 countries) | 292 (15; incl. AFW/AFE regions, TUN, RUS, BOL, LBN) |
| approval year before the country's first rating | 1,246 (mostly 2000-2004) | 3,074 (DSA starts 2007; many countries assessed later) |
| back-fill would fill | 1,246 | 3,074 |

| S&P/DSA approach | projects in regression |
|---|---:|
| carry-forward + `sp_unrated` / `dsa_not_assessed` dummies | 3,087 |
| carry-forward only, drop the rest | 597 |
| carry-forward + back-fill, drop the rest | 2,618 |

## Constructed trade % GDP (on top of the full approved path, 3,087)

| trade source, filled in order | trade null | projects |
|---|---:|---:|
| regression5 `NE.TRD.GNFS.ZS` | 676 | 3,087 |
| + WDI `NE.TRD.GNFS.ZS`, 2026 vintage | 610 | 3,094 |
| + exports % GDP + imports % GDP | 610 | 3,094 |
| + (exports + imports, US$) / GDP US$ | 610 | 3,094 |
| + BoP `BX.GSR.GNFS.CD` + `BM.GSR.GNFS.CD` / `NY.GDP.MKTP.CD` | 64 | **3,429** |

BoP vs national-accounts trade where both exist (4,873 country-years): corr 0.974, median abs diff 1.0 pp.
Still null: AFG, XKX, YEM, SSD, MMR (no BoP either).

## Correction: order matters (2026-12-04)

The table at the top applies V-Dem *before* the PID-any and ESF changes, which makes V-Dem look like +31.
In the order the work happens (PID any + ESF first), V-Dem brings back 558 projects, exactly the
number of projects where polity2 was the only null control.

| order: PID any + ESF first | projects |
|---|---:|
| PID any + ESF, R controls as today | 2,812 |
| + V-Dem for polity2 | 3,370 |
| + WDI oil/gas rents, no zero-fill | 3,322 |
| + trade BoP fallback, DAC zero-fill kept | **3,683** |
| + trade BoP fallback, DAC zero-fill removed | 3,429 |

## Target: projects in scope if every control were populated (null_fill/target.py, current data)

Scope = R's non-control filters: approved 2000-2021, real country, IBRD/IDA amount, sector_1 infra flag,
PID date (any of 3 types), prep time >= 0 and under the 1% cap, env risk (Safeguards, else ESF).

| scope filter (cumulative) | projects | lost |
|---|---:|---:|
| all WB projects | 28,281 | |
| approved 2000-2021 | 12,150 | -16,131 |
| not Dropped | 10,488 | -1,662 |
| real country (not region / multi-country) | 9,980 | -508 |
| has totalamt (IBRD + IDA commitment) | 6,831 | -3,149 (grant-only projects) |
| has PID date (any type, today's pull) | 5,993 | -838 |
| prep time >= 0 and under 1% cap | 5,855 | -138 |
| env risk (Safeguards, else ESF) | **4,513** | -1,342 |

| definition choices | target | infra sector_1 |
|---|---:|---:|
| Dropped excluded, totalamt, PID today | 4,513 | 2,386 |
| Dropped excluded, totalamt, PID today + regression5 | **4,837** | 2,518 |
| Dropped kept (as R does), totalamt, PID today + regression5 | 5,384 | 2,844 |
| Dropped excluded, + grant-only (curr_total_commitment), PID today + regression5 | 6,060 | 3,208 |
