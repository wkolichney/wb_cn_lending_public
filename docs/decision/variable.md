# Variable decisions

The central record of what each regression variable is, where it comes from, and what changed from the old (Yacine-era) version.
Data findings (counts, coverage, outliers) are in `workbench/write/assistant_note.md`, not here.

## Where the work happens

| Layer | Does | Never does |
|---|---|---|
| SQL | brings each table to its natural grain (joins on keys, `GROUP BY`, `ROW_NUMBER`) | sample cuts |
| Python export (`workbench/wrap_up/after/main_regression_export.ipynb`) | pivots wide, merges, row-count checks, writes the file | drops rows, filters dates, fills (`ffill`/`fillna`), logs, lags |
| R (new, `r_code/new/`) | sample cuts (2000–2021), PID-else-PAD, logs, winsorizing, dummies, lags, 0-fills | — |

Merge rules in the export:
- Every merge declares which side is unique (`validate='many_to_one'`), and the row count must not change.
- Columns already present must keep the same non-null counts after a merge.
- No `ffill`. The old `larger_df.join(wide_steel_df).ffill()` copied values from the project above into every missing cell.

## Input dataset level

WB Major Sector, Sector, and what is infra







## Project level

| Variable | Source | Change from old |
|---|---|---|
| totalamt | `project.curr_total_commitment` | now ibrd + ida + **grant**; old `totalamt` was ibrd + ida only. Log taken in R. |
| lendprojectcost | `project.curr_project_cost` | renamed source column. Log taken in R. |
| sector_1..9 name / pct / is_infra | `project_sector` summed to major sector, `major_sector.is_infra` | sub-sector → major-sector roll-up done at insert (`database/insert_sql/project_sector/`), so R's `harmonise_sector` and the "Agriculture isn't infra" override are no longer needed. Up to 9 slots (old had 10). |
| sector_total_pct, total_infra_pct | same, summed per project | new. R decides what to do with totals ≠ 100. |
| start date (PID) | `document` first date by type, plus `pid_any_*` (PID + PID/ISDS + Program ID) | `pid_any` is built in the export; the PID-else-PAD fallback stays in R. |
| env category | `project.envassesmentcategorycode`, `project.esrc_ovrl_risk_rate` | `env_risk_num`: A=3, B=2, C=1, else NA. `env_cat_ctrl` (control): A/B/C/F, else ESF if an ESRC rating exists or approval ≥ 2018-10-01, else None. Variant `env_risk_esf` (the env outcome used in the drop log): A/B/C, else the ESF rating from ESRC, else an ESF code (H/S/M/L) found in the category column. **Decision (user, 2026-12-21): one env scale, Safeguards A=3, B=2, C=1; ESF H=3, S=2, M=2, L=1** (S could be 3: left to the coauthors). `env_risk_esf` is the env outcome everywhere in the drop log; "A/B/C only" is a toggle (−213 env projects). Code **H** in the category column is ESF "High", not an unknown code: 1 project (P168590, approved 2020-05-18, no ESRC rating), now mapped to 3. Code **U** (54 projects, 40 in the clean pool, all approved 2001–2015, so pre-ESF) is not an ESF level; meaning unknown, left NA. **F** (financial intermediary, 260 in the clean pool) has no A/B/C level; left NA. |

**ESF source (env category).** The World Bank says the ESF "replaces three static categories (A / B / C) with four more readily adjustable categories (High / Substantial / Moderate / Low)", and the rating "is reviewed on a regular basis and may be adjusted throughout the life of a project". Sources: [IEG, Implementing the World Bank's ESF, ch. 2](https://ieg.worldbankgroup.org/evaluations/implementing-world-banks-environmental-and-social-framework/chapter-2-implementing-key); [ESF Implementation Update (pdf)](https://documents1.worldbank.org/curated/en/478361601919090794/pdf/The-World-Bank-Environmental-and-Social-Framework-ESF-Implementation-Update.pdf). Open: the source confirms the four ESF levels, but it gives no one-to-one crosswalk to A/B/C, so the H=3, S=2, M=2, L=1 mapping is our choice, not a World Bank one. ESF ratings can change over a project's life; which vintage the API's `esrc_ovrl_risk_rate` reports has not been checked.

**Why a project has no outcome (durations).** `d1` = start → board (prep), `d2` = board → closing (impl). Both are built in R from dates; neither is a raw column. Counts are in-scope projects that pass sector and amount (from `by_source` in `r_code/new/02_drop_log.R`), each counted once, at the first reason that applies.

| Reason | Outcome | Rule | Raw data | Projects | Origin |
|---|---|---|---|---|---|
| no start document (PID/PAD) | d1 | start date = first PID-type date (`pid_any_first_date`: PID, PID/ISDS, Program ID), else the PAD date; NA if both missing | PID and PAD dates both **null** | 1,628 | old R required a PID or PAD start date (`wb_data_prep.R:103-108`) |
| start after board date | d1 | negative duration → NA | dates present, start later than board | 131 | old R: negative durations → NA (`wb_data_prep.R:284`) |
| no closing date | d2 | NA closing date → NA | `closingdate` **null** | 115 | NA passes through, as in old R |
| closing before board date | d2 | negative duration → NA | dates present, closing earlier than board | 18 | old R: negative durations → NA (`wb_data_prep.R:285`) |
| still open | d2 | closing date after the data date (2026-12-21) → NA. For Active projects the closing date is the *planned* close, not an actual one | `closingdate` present, in the future (532 Active, 7 Closed) | 539 | old R did the same against `Sys.Date()` (`wb_data_prep.R:281-286`); new R uses a fixed `DATA_DATE` so reruns match |

Open:
- None of these rules was written down as a decision before 2026-12-21. They are inherited from the old R, and "still open" is not yet confirmed with the coauthors.
- Dropping still-open projects right-censors implementation time: recent projects that run long drop out, so recent cohorts look shorter. A duration/survival model would keep them. That's a modeling choice for the coauthors.
- The 7 Closed projects with a future closing date look like WB data errors (guess, not checked).

**What being dropped for a date reason says about a project** (checked on the same pool unless marked *guess*):
- **No start document (1,628):** the project is in the WB project list, but our document table has no PID or PAD for it at all (no first or last date). 1,614 are Closed. By approval year, the share missing is 17% (2000–05), 25% (2006–10), 23% (2011–15) and 3% (2016–21). So this isn't just "old projects", and prep loses most in 2006–15. By lending instrument (`lendinginstr`, checked): **Technical Assistance Loans are missing a start document 82% of the time (390 of 478)**, Emergency Recovery Loans 35% (94 of 270), Specific Investment Loans 21% (250 of 1,168), Investment Project Financing 11% (665 of 5,934), and Development Policy Lending 10% (101 of 1,016). *Guess:* TA loans may be documented under other names or not disclosed as PIDs/PADs.
- **Start after board (131):** a start document exists, but its date falls after approval. 122 take the PID date, 9 the PAD date. Median gap 53 days, a quarter within 14 days, max about 7 years. *Guess:* the document date is a disclosure date, so a short gap is a late-posted or updated PID; a gap of years is a later document (e.g. a restructuring), not the project's start.
- **No closing date (115):** 108 are Closed, so a closing date should exist. A WB data gap.
- **Closing before board (18):** all Closed, closing 23 days to about 3 years before approval. Impossible dates. *Guess:* a data-entry error or a date taken from a different operation.
- **Still open (539):** 521 were approved 2016–21 and 18 in 2011–15. Planned closing dates run 2026–2033 (median 2027). So 19% of the 2016–21 cohort has no implementation time yet: the censoring sits almost entirely in the latest cohort.


## Country-year controls

| Variable | Source | Change from old |
|---|---|---|
| gdp_usd | `wb_indicator_value` NY.GDP.MKTP.CD (current US$) | denominator for current-US$ numerators (e.g. china_exp_pct) |
| gdp_pc_const (for log_gdp) | NY.GDP.PCAP.KD (per capita, constant 2015 US$) | old used total GDP in constant US$ (NY.GDP.MKTP.KD), which is not loaded. Constant total GDP = gdp_pc_const × pop, built in R; log taken in R. |
| pop (for log_pop) | SP.POP.TOTL | log taken in R |
| gdp_growth | NY.GDP.MKTP.KD.ZG | — |
| resource_rents | NY.GDP.TOTL.RT.ZS | — (total rents already include oil and gas) |
| oil_rents, gas_rents | NY.GDP.PETR.RT.ZS, NY.GDP.NGAS.RT.ZS (rents, % of GDP) | **replace `log_oil_prod` / `log_gas_prod`** (Ross-Mahdavi production volumes, which end in 2014) |
| fdi_pct_gdp | BX.KLT.DINV.WD.GD.ZS | — |
| ext_debt_gni | DT.DOD.DECT.GN.ZS | — |
| inflation | FP.CPI.TOTL.ZG | — |
| inflation_deflator | NY.GDP.DEFL.KD.ZG (GDP deflator) | new: fallback where CPI inflation is missing (e.g. Argentina). The fallback itself is applied in R. |
| trade_pct_gdp | NE.TRD.GNFS.ZS | — |
| bop_exports_usd, bop_imports_usd | BX.GSR.GNFS.CD, BM.GSR.GNFS.CD (balance of payments, current US$) | new: trade fallback where trade_pct_gdp is missing, (exports + imports) ÷ gdp_usd. The fallback itself is applied in R. |
| wgi_ge, wgi_pv | GOV_WGI_GE.EST, GOV_WGI_PV.EST | any fill for missing years is done in R |
| dac_oda | `dac_oda.oda_disb_usd_mn` | log taken in R |
| ideal_pt_chn, ideal_pt_usa | `un_voting.ideal_point_distance`, counterpart CHN / USA | — |
| china_exp_pct | `trade_china.exports_to_china_usd` ÷ GDP (current US$) | export ships both parts; the ratio is computed in R |
| china_fdi (t0, lag3) | `china_fdi.fdi_stock_chn_hkg_mac_usd` | lags built in R |
| dsa (moderate/high/distress) | `dsa_credit.dsa` | dummies built in R |
| sp_rating_num | `dsa_credit.rating_id` → `credit_lookup.s_p` | numeric scale built in R |
| democracy | `vdem.v2x_polyarchy` (+ `v2x_libdem`) | **replaces `polity2`** (Polity5 not loaded; `democracy` table is empty) |
| v2x_pubcorr | `vdem.v2x_pubcorr` | — |
| num_conflicts, war, intrastate_conflict | `ucdp_conflict` `GROUP BY iso3, year` (COUNT, intensity_level = 2, type_of_conflict 3/4) | collapse stays in SQL; the "no row = 0" fill **moves to R**, only for real countries in UCDP's covered years. `conflict_active` built in R. |
| china_steel | `china_steel` (year only, no iso3) | joined on year, never as a one-row wide frame |

## Not in the database

| Variable | Why |
|---|---|
| infra_lag0/1/3, total_lag1 (treatment) | AidData CLG-LMIC, read from xlsx in R |
| Taiwan recognition | no table |

## Open decisions

- Join year for controls: `approval_year` (old export) or `pid_year` (what R uses for the Chinese-finance lags). Proposal: merge on approval year and also export the country-year panel as its own sheet, so R can re-key it.
- Whether R's start date switches from plain PID to `pid_any_first_date`.
- Whether oil/gas rents and total `resource_rents` go in the same model (overlap).
- log_gdp from gdp_pc_const × pop (constant 2015 US$) vs loading NY.GDP.MKTP.KD directly.
