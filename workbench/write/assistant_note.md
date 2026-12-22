# Assistant notes: stat findings

Claude's notes on stat findings from the workbench. Each entry says what was
**checked** (computed or read off real output) and what is a **guess**.

---

## 2026-12-20 · china_fdi · O vs SCC agreement (worksheet_v2, Part 3)

**Setup:** inner-join `o` and `s` on host × counterpart × year, keep cells where
both are > 0 (n = 840), ratio = SCC / O.

### Quantiles (checked: notebook output)
| stat | SCC / O |
|---|---|
| p10 | 0.127 |
| p25 | 0.384 |
| median | 1.02 |
| p75 | 1.979 |
| p90 | 4.494 |

- The two sides agree **on average** (median ≈ 1) but not **cell by cell**: half the
  pairs differ by about 2.6× or more in one direction or the other.
- **The low tail is heavier** (checked, arithmetic on the quantiles): log p10 = −2.06,
  log p90 = +1.50. When the sides disagree, China's side more often reports **less**
  than the host.
- `(ratio == 1).mean()` = 0.0 is the share of **exact** float matches (the print
  label "mean" is misleading). Exact float matches almost never happen, so this
  number says little. Next: the share within a tolerance (e.g. `np.isclose`, 5%).
- **Not yet checked:** how many pairs the `> 0` filter drops (negatives and zeros).

### Biggest disagreements, by abs(log ratio) (checked: read off the step 11 output)
- **The gaps persist by host.** The same hosts sit at the top year after year: PRT
  (2018–2025), GTM, PAN, DOM, CYP, SYC, BWA, SVK, SVN.
- **The top is small economies:** Central America (GTM, PAN, DOM, HND, CRI), small
  Europe (PRT, SVN, EST, CYP, ISL, ALB, MKD, MNE), small Africa (TGO, GHA, BWA, SYC).
- **Big hosts sit at the bottom:** AUS, JPN, KOR, SGP, MYS, THA, IND, ZAF.
- **The extremes are huge:** GTM 2021 = 8.78 in log terms, about 6,500×; PAN 2023 about 710×.

### Guesses (not checked)
- Small stocks swing hard in log terms, which would explain why small hosts sit at the
  top. To test: correlate abs(log ratio) with log(O value).
- GTM 2021 and similar cells could be a units mismatch or a near-zero value on one side.
  To test: look at the raw `OBS_VALUE_x` / `_y`.
- HKG may drive a lot of the gaps. To test: re-run with `COUNTERPART_COUNTRY`, which the
  step 11 output dropped (AUS 2018, JPN 2020 and NLD 2022 each appear twice).

### What it means for the regression
- Gaps that are persistent and host-level are absorbed by **country fixed effects**,
  *as long as a host doesn't switch between O and SCC across years* in `best`.
- **Open check (most important):** count the hosts that have both `DV_TYPE` values in
  `best`. If they switch, the gap shows up as fake jumps within the host.

### To do
1. ~~Re-run step 11 with `COUNTERPART_COUNTRY` and the **signed** log ratio.~~ Done, see below.
2. ~~Look at the raw values for GTM 2021.~~ Done, see below.
3. Count the pairs the `> 0` filter drops.
4. Run the O/SCC switching check in `best`.

---

## 2026-12-20 · china_fdi · step 11 redo: signed log ratio by counterpart and host

`log_ratio = log(SCC / O)`. Below 0 means China's side reports **less** than the host.

### Checked (from the top-25 list and the `by_host` table, n ≥ 3)
- **CHN drives the extremes, not HKG.** 24 of the top 25 cells are CHN; the only HKG
  case is PAN–HKG (2023–25). The counterpart summary table hasn't been run yet, so this
  holds only for the extremes.
- **GTM 2021 is not a units error.** O = 39.1M and SCC = 6,000, a factor of about 6,520,
  which is not a power of 10. China's side is just tiny and jumps around (GTM SCC values
  across years: 6,000 / 96,900 / 473,000 / 697,900).
- **Some China-side values repeat exactly:** MKD SCC is 2,030,000 in both 2018 and 2019.
- **The disagreement goes both ways, depending on the host:**
  - SCC well **below** O: GTM, PRT, DOM, MKD, HND, AZE, NOR, CRI, CYP, PRY (mean log −2 to −4.6).
  - SCC well **above** O: PAN–HKG, TGO, BWA, SVN, SYC, PHL, GHA, BHR, ARM, CIV (mean log +1.6 to +5.7).
- **PAN–HKG:** HKG's side shows about 12.0B every year for 2023–25; Panama's side shows 17–36M.
- **Steady vs jumpy (std of log ratio within host × counterpart):**
  - Steady level gap (std < 0.6): BWA 0.32, CIV 0.36, PHL 0.52, PRY 0.58, PRT 0.58.
  - Jumpy (std > 1.8): GTM 2.03, GHA 1.98, NOR 1.83.
  - Most of the rest are around 1, meaning e^1 ≈ 2.7× noise from one year to the next.

### Guesses (not checked)
- **Taiwan:** GTM and PRY still recognize Taiwan, and HND, DOM, PAN and CRI switched
  recently. Their "China" in O may include Taiwan, or China's side may under-record
  these hosts. To test: check whether the gap changes around each host's switch year
  (DOM 2018, HND 2023).
- **PAN–HKG about 12B:** HK-registered holding companies (ports, shipping) that Panama
  doesn't attribute to HK. To test: check whether O for PAN lists the same investment
  under another counterpart.
- **The repeated SCC values (MKD)** may be a carry-forward on China's side, not new data.

### What it means for the regression
- Hosts with a steady gap (PRT, BWA, PHL) are fine under country fixed effects if the
  source doesn't switch.
- Jumpy hosts (GTM, GHA, NOR) have real within-host noise. Fixed effects won't fix it,
  so consider a robustness check that drops them.
- A typical std around 1 is large. **Which side is noisier** matters for O-else-SCC. Open check.

### To do
1. Run the counterpart summary table (cell 2 of the step 11 redo).
2. ~~Run the O/SCC switching check in `best`. Still the most important.~~ Done, see below.
3. Count the pairs the `> 0` filter drops.

---

## 2026-12-20 · china_fdi · O/SCC switching in `best` (stats.ipynb §9)

### Checked (from stats.ipynb output)
- **114 of 466 series (24%) mix O and SCC** across years (a series = host × counterpart).
- **The most frequent switchers are all MAC** (BWA, EST, CZE, GNB and TGO flip 6–7 times).
- **91 switching series have no overlap year,** so the O-vs-SCC gap can't be measured for them.
- **18 switching series have an estimated fake jump of more than 2×.** Top 15:
  - **Well measured (≥ 4 overlap years):** TGO–CHN 51×, DOM–CHN 43×, BWA–CHN 21× (2 switches),
    SYC–CHN 20×, NOR–CHN 12×, PLW–CHN 5.8×, ARM–CHN 5.3×, BEN–CHN 5.2×, NLD–HKG 3.9×.
  - **Only 1–2 overlap years (weak):** KIR–CHN 101×, SGP–MAC 31×, NAM–CHN 22×, LSO–CHN 17×,
    MDG–CHN 11×, MMR–CHN 3.1×.
- **GTM–CHN never switches.** It is all O for 2010–2025 (2016 is missing), so the huge
  GTM gap never enters the series. It does have a dip in 2012 (1.04M between 24.4M and 10.2M).

### Guesses (not checked)
- MAC switching probably barely moves the totals because MAC values are mostly 0 (see
  macao_only_zero = 765). To test: the OBS_VALUE around MAC switch years.
- The GTM 2012 dip looks like a reporting blip, not a real drop.

### What it means for the regression
- In the mainland and combined columns, **DOM, TGO, BWA, SYC and NOR have fake level jumps
  of 12–50× at the switch year.** Country fixed effects won't absorb a jump inside a host's series.
- The 91 unmeasurable switches are a blind spot of unknown size.
- This is a methodology decision for the user. Options: (a) one source per series (e.g. the
  source with the most years), (b) splice SCC onto O using the measured mean_log, (c) flag
  or drop switching series as a robustness check.

### To do
1. Paste the 9b count line ("series with >=1 switch"), which is the denominator for 91 and 18.
2. Eyeball DOM–CHN, TGO–CHN and BWA–CHN with the GTM cell.
3. Counterpart table (§7) and `> 0` drop counts (§4): still not pasted.

## 2026-12-20 · wrap_up · test DB controls vs slop DB vs regression3/5

Scripts + CSVs: scratchpad (`compare.py`, `reg3_vs_test.csv`, `reg5_vs_test.csv`), not in repo.

**Slop vs test (overlapping tables)**
- country, country_alternate identical. **checked**
- project: test 28,289 vs slop 28,281; 8 new in test, none dropped; ~45 boardapprovaldate / ~30 pdo cell diffs on common ids (API refresh 12-03 → 12-09). **checked**
- project_sector: slop has 254 projects test lacks; 10 projects differ in row count. **checked**
- dsa_credit: 3,124 common rows, dsa and S&P identical; slop also has 164 rows for 2026. **checked**
- vdem polyarchy (2000+): 4,201 rows, identical. **checked**
- WDI shared codes: PETR/NGAS rents identical; GDP/trade 88–97% within 0.1%, corr ≈1 (vintage revisions). **checked** (cause = guess)

**reg3 vs reg5**
- Same 10,631 projects, same 133 columns. Every control equals reg5 where both non-null; reg3 only adds values (0 cases reg5-only). **checked**
- reg3 controls vary within iso3-year (up to 20 cty-years per var); reg5 never does. reg3 dsa filled back to 2000 (DSA starts 2005). → reg3 is an imputed/filled reg5. **checked** facts; "imputed" is a **guess**.

**reg5 vs test (2,998 iso3-years, same-year join; lag-1 fits far worse → no lag)** **checked**
- Exact/near-exact: UN voting (100%), v2x_pubcorr (100%), NY.GDP.TOTL.RT.ZS (100%), S&P (100%), dsa (100%; 82 reg5-only rows = 2026), conflict vars (98.9–99.6%), china_steel. **checked**
- Vintage-level diffs (corr ≥0.99): WDI GDP/CPI/FDI/trade/pop 70–98% match. WGI GE/PV corr 0.99 but median abs diff 0.05. **checked**; revision cause = **guess**
- china_fdi_flow in reg5 = 92.6% match to test `fdi_stock_chn_hkg_mac_usd` (corr 0.9999) → reg5 column is mislabelled stock. **checked**
- dac_oda_received: match 0%, corr 0.63, reg5/test ratio median 0.05 → different measure, not units. **checked**; which measure = **open**
- Test gains coverage: S&P +944 cty-years, fdi +572, ODA +272, china_exports +186. **checked**

**Not in test DB at all:** NY.GDP.MKTP.KD / gdp_2015usd (test has MKTP.CD), china_export_pct_gdp (reg5 used KD GDP), taiwanrecognition, oil/gas prod & value (test has rents %), polity2 (test has vdem polyarchy/libdem), totalamt / lendprojectcost (slop had project_amount). **checked**

Open checks / to-dos:
- Decide: add NY.GDP.MKTP.KD, or switch the export share to current USD (more consistent: trade is current USD).
- Find what reg5 ODA was (net ODA received from all donors? DAC-only?) before trusting the test ODA swap.
- Decide on taiwanrecognition, oil/gas prod, polity2: drop or source.
- totalamt / lendprojectcost: port project_amount from slop, or drop.
- Do not use reg3 as a benchmark for coverage; its extra values are fills.

## 2026-12-20 · country source for control-variable inserts · country_alternate.csv vs MySQL
- **checked**: `wb_proj_doc` (real) `country` has 189 rows incl. the 10 WB region codes; `country_alternate` 248 rows. CSV has 253 rows, 5 with null iso3.
- **checked**: excluding NOT_A_COUNTRY, iso3 sets are identical (179) and name→iso3 maps are identical (238 names, 0 mismatches).
- **checked**: so moving the 8 inserts (china_fdi, conflict, dac_oda, dsa_credit, trade_china, un_voting, vdem, wb_indicator) to read MySQL changes no inserted rows today.
- **checked**: iso3 came from the source itself in 6 (fdi, oda, trade, un_voting, vdem, wb_indicator); from names via countryshortname in conflict and DSA; DSA ratings use source `iso3_d`. china_steel has no country.
- Open: test DB (`wb_proj_doc_draft`) not compared; a DB_TARGET="test" run reads countries from there.

## 2026-12-21 · drop table (4a/4b) · import-view nulls in `wb_proj_doc`
Rule: a NULL at import in any regression variable drops the project. No R handling. Code: `workbench/drop_table/pipeline/`, output `workbench/drop_table/output/drop_table_import.xlsx`.
- **checked**: 28,324 projects → 12,150 approved 2000–2021 → 12,037 with iso3 → 11,441 not regional. All 113 no-iso3 window projects are WB region names (ECA, OECS, Central Asia...), so they are regional too.
- **checked**: kept after every null drop: prep 830, impl 923, env 591 (of 11,441).
- **checked**: the biggest blockers, in-scope `any`: dsa 7,710; china_fdi 6,905; sp_rating 5,415; env_category 2,688; pid_first_date 2,562; closingdate 1,670; trade_pct_gdp 1,305; ext_debt_gni 988.
- **checked**: only-blocker (prep): dsa 1,787, sp_rating 453, china_fdi 379, pid 127, trade 21, inflation 20.
- **checked**: loader drops (insert_sql) that hit in-scope projects: china_fdi YEAR_MIN=2009 (4,634 projects; the raw DIP file also starts 2009), Macao-only total set NULL (1,999), EXCLUDE_HOST CHN (203); project_sector rows with no major sector (37, approximate: local WB file is 11-26, the DB load is 12-20). NOT_A_COUNTRY only hits regional projects.
- **checked**: no silent loader drops: 0 `loader_unexplained` for wb_indicator, dac_oda, trade_china, china_fdi (raw snapshot has no value the DB lacks).
- **checked**: patterns match 01_filter.md: WGI 2001 gap (492 projects), ARG inflation 129, ROU/HRV ext debt, CHN ideal_pt_chn self-pair 356, small islands missing V-Dem.
- **checked**: `curr_total_commitment` = ibrd + ida + grant in 99.0% of window rows (ibrd + ida alone: 57.8%), so it is not the old totalamt. 56 window rows are 0.
- **checked**: 3 random projects' flags (PAK 2001, CHN 2012, STP 2021) match direct SQL.

Open checks / to-dos:
- dsa / sp_rating: NULL means "not assessed / not rated", not unknown. In the prep waterfall, 3,116 remain just before dsa and 830 after dsa + sp_rating (order-dependent; v2x after them drops 0). Decide whether they belong in the drop rule (R uses dummies).
- china_fdi: 2000–08 has no source at all. Same question.
- totalamt: decide which amount the regression uses (curr_total_commitment includes grants).
- 4c (regain): compute what each choice brings back (PAD for PID, ESF→A/B/C, WGI 2001 mean, BoP trade fill, dsa/sp as categories).
- Rerun once the local `wb_project.xlsx` matches the 12-20 load, so the is_infra loader reasons are exact.

## 2026-12-21 · drop table (4a/4b) · decisions on the open items above
- Decided (user): dsa and sp_rating NULLs stay as drops for now.
- Decided (user): totalamt = `curr_total_commitment` for now (config `TOTALAMT_COL`). This table checks the import/insert versions; matching it to the export code is a later step.
- Decided (user): the is_infra loader reasons are fine as is, even with the 11-26 vs 12-20 file vintages.
- **checked**: the rerun after the config change gives the same counts (prep 830, impl 923, env 591).
- Open: 4c regain choices; tie to the export code edits.

## 2026-12-21 · wrap_up export · sector % at project × major grain
Query: `SUM(sector_percent)` by project × major_sector_name from `project_sector` + `major_sector`, ranked with ROW_NUMBER (notebook `wrap_up/after/main_regression_export.ipynb`).
- **checked**: 41,940 rows = 41,940 distinct project × major, so no duplicate majors after the SUM. 23,131 projects.
- **checked**: 6,258 of 23,131 projects have a sector total ≠ 100. Median and 75th percentile of those totals are 0, so at least ~4,700 projects total exactly 0. Max 153.
- **checked**: some totals are over 100 (e.g. P150481 153, P126452 151, P147402 126, P123706 122).
- **checked**: `project_sector` covers 23,131 projects; the 12-21 drop-table entry counts 28,324 in `project`. So ~5,200 projects have no sector rows at all.
- **guess**: the zero-total projects are mostly old (pre-2000), where WB lists sectors without percentages. Not checked.
- **guess**: over-100 totals are source errors. R drops projects with any major-level slot > 100 or a total of 0 (`wb_data_prep.R:165-174`).

Open checks / to-dos:
- Split the ≠ 100 projects into = 0, 0–100, > 100; get the approval-year spread of each, inside the 2000–2021 window.
- Check 3 (ranks 1..n, max rank) did not print; confirm whether its assert failed.
- How many of the ~5,200 projects with no sector rows are in the 2000–2021 window.

## 2026-12-21 · wrap_up export · sector totals inside the 2000–2021 window
- **checked**: in window, 12,087 projects have sector rows and 63 have none. 12,087 + 63 = 12,150, matching the window count in the drop-table entry.
- **checked**: in-window totals: 100 → 11,735; 1–99 → 227; 0 → 115; >100 → 10. Outside the window: 5,901 zeros, 5,138 at 100, 5 in 1–99, 0 over 100.
- **checked**: so the zero-total projects are overwhelmingly out of window (5,901 of 6,016). This replaces the earlier "mostly pre-2000" guess. Split by before 2000 vs after 2021 not checked.
- **checked**: all 10 projects over 100 are in window (the same 10 listed in the entry above).
- **guess**: the 227 partial (1–99) projects lost rows set to NULL on purpose ((Historic)Multisector / Sector not applicable) or are under 100 in the WB source. Not checked.

Open checks / to-dos:
- Decide in R (not in the export): drop or keep the in-window 115 zero, 227 partial, 10 over-100 and 63 no-sector projects (415 total, ~3.4% of 12,150).
- Export a per-project sector total column so R can apply that rule.
- For the 227 partial: compare with raw WB rows to see whether the missing % went to dropped majors.

## 2026-12-21 · wrap_up export · first/last document per project × doc_type
Query: ROW_NUMBER asc/desc by (doc_date, doc_id) within project × doc_type, 7 doc types, NULL doc_date excluded.
- **checked**: 59,953 rows (first + last), 16,190 projects with at least one dated doc of these types. Max 2 rows per project × doc_type.
- **checked**: rows by type: PID 14,435; ISR 13,608; Procurement Plan 10,796; ICR 9,007; PAD 7,078; Program ID 2,895; PID/ISDS 2,134. These are rows, not projects (a type with 2+ docs gives 2 rows).
- **guess**: PID/ISDS and Program ID are what `pid_any` adds over the plain PID. Gain in projects not checked.

Open checks / to-dos:
- In the 2000–2021 window: projects with a plain PID first date vs `pid_any` vs PID-or-PAD (the R start-date rule).
- How many NULL-dated docs the filter removed, and whether any project lost its only PID to it.

## 2026-12-21 · wrap_up export · pid_any gain over plain PID
`docs_wide`: one row per project, 43 doc columns + pid_any first/last (id, name, date, type).
- **checked**: 16,190 projects, unique. Plain `pid_first_date` filled for 10,149; `pid_any_first_date` for 13,056, a gain of 2,907 projects (all years, not only the window).
- **checked**: pid_any first type: pid 10,097; prog_id 1,570; pid_isds 1,389.
- **checked** (arithmetic): 10,149 − 10,097 = 52 projects have a plain PID, but an earlier PID/ISDS or Program ID wins as their first.
- **guess**: most of the 2,907 gain is FY16–FY21 PID/ISDS, i.e. the "2016-2020 scraping gap" in `wb_data_prep.R:32`. Year split not checked.

Open checks / to-dos:
- Same counts inside the 2000–2021 window, plus PID-or-PAD on top of pid_any (the R start-date rule).

## 2026-12-21 · wrap_up export · ucdp_conflict grain
- **checked** (user's query): `ucdp_conflict` has 1,182 rows but 776 distinct (iso3, year). So it is not one row per country-year and needs a GROUP BY before merging.
- **checked**: the old export ([main_regression_export.py:333-346]) collapsed it to num_conflicts, war (intensity_level = 2), intrastate_conflict (type_of_conflict 3,4), then filled every non-match with 0.
- **guess**: the 0-fill is wrong outside UCDP's year range and for region iso3 codes (e.g. AFR), where "no row" means not covered rather than no conflict. Year range not checked.

Open checks / to-dos:
- MIN/MAX year in `ucdp_conflict`, to bound where R may 0-fill.
- Do the 0-fill in R, limited to covered years and real countries. Not in the export.

## 2026-12-21 · wrap_up export · oil/gas and GDP indicators loaded
- **checked** (user's `wb_indicator` query): loaded codes matching oil/fuel/gas/GDP level are NY.GDP.MKTP.CD (GDP, current US$), NY.GDP.MKTP.KD.ZG (growth), NY.GDP.NGAS.RT.ZS (gas rents % GDP) and NY.GDP.PETR.RT.ZS (oil rents % GDP).
- **checked**: NY.GDP.MKTP.KD (constant US$) is not loaded, so `log_gdp` can only come from current US$ unless it is added.
- **guess** (WDI definition, not checked in data): NY.GDP.TOTL.RT.ZS total rents already include oil and gas rents, so all three in one model double-count.

Open checks / to-dos:
- Coverage of PETR/NGAS for 2000–2021 country-years vs the old oil/gas production variables.
- Correlation of resource_rents with oil + gas rents, to inform the overlap decision.

## 2026-12-21 · wrap_up export · correction: constant GDP is reachable
- **checked** (`database/insert_sql/wb_indicator/config.py:29-44`): the loader lists 16 codes. They include NY.GDP.PCAP.KD (GDP per capita, constant 2015 US$), BX/BM.GSR.GNFS.CD (BoP exports/imports, trade fallback) and NY.GDP.DEFL.KD.ZG (deflator, CPI fallback).
- This corrects the earlier entry, which said `log_gdp` could only come from current US$. Constant total GDP = PCAP.KD × SP.POP.TOTL.
- **guess**: all 16 codes are in `wb_indicator_value`. This comes from the config, not a DB count.

Open checks / to-dos:
- `wb_indicator_df['indicator_code'].nunique()` should be 16.
- **checked** (follow-up, same day): `wb_indicator_value` has 16 distinct codes and all are in `WB_SHORT` (assert passed). The guess above is resolved.

## 2026-12-21 · wrap_up export · wb_indicator wide
- **checked**: 67,154 long rows with 0 NULL values pivot to 4,654 country-years × 16 indicators, with no duplicate (iso3, year). All 67,154 values landed in the wide table, none lost or invented.
- **guess**: the 4,654 country-years are not a full grid (16 × 4,654 = 74,464 > 67,154), so about 7,300 indicator-year cells are missing. Which indicators and years were not checked.

Open checks / to-dos:
- Non-null count per indicator inside 2000–2021, to see which controls drive drops.

## 2026-12-21 · wrap_up export · un_voting wide
- **checked**: `un_voting` pivots to 4,330 country-years × (agree, ideal_pt) × (chn, usa), with no duplicate (iso3, year). 17,268 non-null values in long = 17,268 in wide.
- **checked** (arithmetic): 4,330 × 4 = 17,320, so 52 cells are missing. Which counterpart and years were not checked.

Open checks / to-dos:
- Coverage of ideal_pt_chn/usa inside 2000–2021.

## 2026-12-21 · wrap_up export · other country-year sources
- **checked**: each is unique on (iso3, year): trade_china 4,580 rows; china_fdi 3,016; dac_oda 3,565; dsa_credit + credit_lookup 3,124; vdem 4,201.
- **guess**: the coverage differences (3,016 to 4,654 country-years across sources) will be the main source of NaNs in the controls. Not checked inside 2000–2021.

Open checks / to-dos:
- Per-source coverage inside 2000–2021 once `ctrl_cy` is merged onto projects.

## 2026-12-21 · wrap_up export · ctrl_cy country-year panel
- **checked**: an outer merge of 8 sources (wb, un, trade, fdi, oda, dsa, vdem, ucdp) gives 4,654 rows, unique on (iso3, year), with no `_x`/`_y` column clashes. Every source's non-null counts are unchanged.
- **checked** (arithmetic): 4,654 is the same as `wb_wide` alone, so every other source's (iso3, year) keys fall inside the WB indicator key set.

Open checks / to-dos:
- Years covered by `ctrl_cy` (min/max) vs the 2000–2021 window and the lags R needs.

## 2026-12-21 · wrap_up export · controls merged onto projects
- **checked**: `ctrl_cy` left-merged onto `reg_proj_base` on (iso3, approval_year): 28,324 rows, 134 columns, non-null counts of all pre-existing columns unchanged.
- **checked**: `gdp_usd` is non-null for 13,135 projects in all years. In 2000–2021 it is 11,376 of 12,150 projects, so 774 in-window projects have no GDP.
- **guess**: most of the 774 are region or multi-country codes (e.g. AFR) with no WDI row. The rest are country-years where GDP itself is missing. The split was not checked.

Open checks / to-dos:
- `iso3` value_counts of the 774 in-window projects with no gdp_usd, for the drop table (deliverable 4).

## 2026-12-21 · wrap_up export · steel merged on approval year
- **checked**: `china_steel` covers 1990–2025 with one row per year. Merged on approval_year (many_to_one): 28,324 rows, 136 columns, pre-existing non-null counts unchanged.
- **checked**: all 12,150 in-window (2000–2021) projects have china_steel_mt.
- This replaces the old `join(wide_steel_df).ffill()`, which joined on row position and forward-filled the whole frame.

Open checks / to-dos:
- None for steel. R builds any rolling windows from the year sheet.

## 2026-12-21 · wrap_up export · regression6 xlsx read-back
- **checked**: `project_document_regression6.xlsx` reads back with the same shape on all 3 sheets: project 28,324 × 136, ctrl_cy 4,654 × 40, steel 36 × 3. ctrl_cy and steel have the same non-null counts.
- **checked**: project differs in only 1 cell. `pp_first_name` is the literal string `'NULL'` for one project. Excel stores it as text, and pandas' default `read_excel` turns `'NULL'` into NaN, so the file itself is fine.
- **guess**: the `'NULL'` string came from the document source or insert, not a real name. How many `document.doc_name = 'NULL'` rows exist was not checked.

Open checks / to-dos:
- `SELECT COUNT(*) FROM document WHERE doc_name = 'NULL';` and decide whether the document insert should store a real NULL.
- **checked** (follow-up, user's screenshot): 5 `document` rows have doc_name = the string `'NULL'` (shown as text, not Workbench's NULL badge): doc_id 11865333, 27062645, 27193715, 27193931, 27737510. Only 27062645 (Procurement Plan, 2016-12-12) reaches the export, as one project's `pp_first_name`.
- **checked** (follow-up): with `keep_default_na=False, na_values=['']` (read the way R's readxl reads), all 3 sheets read back with the same shape and non-null counts. Deliverable 1 file verified.

## 2026-12-21 · wrap_up R cleaning (deliverable 2) · counts behind each cleaning rule
Probe: Rscript (scratchpad, readxl defaults) on `dataset/export/2026-12-21-project_document_regression.xlsx`. Scope = approval_year 2000–2021, iso3 not NA, iso3 not in wb_indicator `NOT_A_COUNTRY`.
- **checked**: the file on disk is `2026-12-21-project_document_regression.xlsx`; no file named `project_document_regression6.xlsx` exists. Shapes match the regression6 read-back (28,324 × 136; 4,654 × 40). readxl reads dates as POSIXct.
- **checked**: window 12,150 → scope 11,441 (same as the drop table).
- **checked**: start date filled, in scope: plain PID 6,623; pid_any 8,879; PID-else-PAD 7,473; pid_any-else-PAD 9,030. pid_any is never later than plain PID (0 rows).
- **checked**: sector_total_pct in scope: 100 → 11,044; partial → 225; 0 → 105; over 100 → 9; NA (no sector rows) → 58.
- **checked**: curr_total_commitment in scope: 52 are 0, 137 are NA.
- **checked**: ctrl_cy spans 2000–2025 only, and UCDP has rows in 2000–2025 with 0 regional rows. 8,195 in-scope projects have NA num_conflicts (the "no row" cases the 0-fill turns into 0).
- **checked**: inflation NA 641 → 41 after the deflator fallback; CPI vs deflator correlation 0.85. trade_pct_gdp NA 1,305 → 140 after the BoP fallback; trade vs BoP correlation 0.97, median absolute gap 1.1 pp.
- **checked**: gdp_pc_const NA 93, pop NA 0, so constant GDP is NA for 93 in-scope projects.
- **guess**: ctrl_cy starting in 2000 means any lag or `pid_year` join before 2000 finds no controls. How many projects that hits was not checked.

Open checks / to-dos:
- Decide: pid_any vs plain PID as the start date (+2,256 in scope).
- Decide: the sector rule for 0 / partial / over / NA (old R dropped only 0 and > 100).
- Decide: drop or flag the 52 zero and 137 NA commitments.
- UCDP's true year range (outside the ctrl_cy 2000–2025 frame) is not visible from the export.

## 2026-12-21 · wrap_up export pipeline · notebook -> pipeline/ rebuild
Run: `py workbench/wrap_up/pipeline/main.py <scratchpad>` on `wb_proj_doc` (read-only session), compared to `dataset/export/2026-12-21-project_document_regression.xlsx`.
- **checked**: the rebuild matches the reference cell for cell, with both read as `keep_default_na=False, na_values=['']`. project 28,324 × 136, ctrl_cy 4,654 × 40, steel 36 × 3, with the same non-null counts per column.
- **checked**: every merge kept the row count and the non-null counts of existing columns, and none added _x/_y. Matched rows: sectors 23,131, docs 16,190, pid_any 13,056, ctrl_cy 13,235, steel 19,886 (of 28,324).
- **checked**: approval_year is non-null for 27,682 projects, the same count as boardapprovaldate. That leaves 642 projects with no approval date, and they can't match a country-year or a steel row.
- **checked**: in the docs pull, (project_id, doc_id) is unique, so the sort for the pid_any first/last pick is deterministic.
- **checked**: in the notebook, cell `eb8e3198` uses `docs_df['doc_short']`, but only `docs_df_copy` gets that column. A fresh top-to-bottom run would raise a KeyError there. The pipeline uses the mapped column, which has the same values.

Open checks / to-dos:
- The 642 projects with no boardapprovaldate: are they all Pipeline/Dropped? Not checked.

## 2026-12-21 · wrap_up R cleaning (deliverable 2 / 4c) · scenario drop log
Test-run in scratchpad on `2026-12-21-0624-project_document_regression.xlsx`, steps 1–10 of `01_clean.R` + the new `02_drop_log.R`.
- **checked**: status filter drops 1,405 projects (1,403 Dropped, 2 Pipeline) that passed every other scope rule; none have a NULL board date. The old R never filtered on status.
- **checked**: scope waterfall 28,324 → 12,150 (window) → 11,441 (country) → 11,269 (sector) → 11,100 (amount) → 9,695 (status).
- **checked**: among the 9,695, outcomes non-NA: d1 7,936; d2 9,023; d3 7,464; env_risk_num 7,018. 131 negative d1, 18 negative d2, 539 closing after 2026-12-21 (set NA).
- **checked**: env codes H (1) and U (43) exist; 689 kept projects with no A/B/C/F have an ESRC rating.
- **checked**: baseline kept with every control non-NA: prep 831, impl 777, env 569.
- **checked**: only-blockers (prep): dsa 1,753; S&P 632; china_fdi 378; d1 118; china_exp_pct 7; oil_rents 2. Every other control blocks 0 projects alone.
- **checked**: single toggles (prep): dsa NA→level +1,753; S&P NA→0+dummy +632; FDI NA→0+dummy +378; FDI reported-only −468; FDI Mainland-only −15; plain PID −385; no PAD −10; no deflator −19; no BoP −20. ODA, WGI interp, CHN self-distance: 0 alone.
- **checked**: "harder stats" bundle (prep) reaches 6,978. The FDI step adds 3,565 once dsa and S&P are filled. The "easier stats" bundle adds 0 in every model.
- **checked**: env ESF mapping (H/S=3, M=2, L=1) adds 213 to env alone, and 616 at the end of the harder bundle.
- **guess**: Python import-view kept counts (prep 830, impl 923, env 591) vs R baseline (831, 777, 569). The impl gap is probably the status filter + future closing dates (Python only needed a non-NULL closingdate). Not reconciled.
- **guess**: the H/S→3 ESF mapping is an assumption, not a WB crosswalk.

Open checks / to-dos:
- Reconcile R baseline vs Python import view by rule (impl −146).
- Order dependence: toggles are measured alone and bundles in a fixed order; Δ is not additive.
- Decide the ESF mapping and whether oil/gas rents enter with resource_rents.

## 2026-12-21 · wrap_up R cleaning (4c) · today's 831 vs note.docx's ~3,683
- **checked** (prep, scratch run): baseline 831 → 3,250 with dsa as a level + S&P 0+dummy + ODA 0-fill (the note.docx 12/14 "harder stats" choices) → 6,408 if china_fdi is also left out of the controls.
- **checked**: with china_fdi in the model, 0 kept projects are from 2000–2008. Projects blocked only by china_fdi: 1,924 in 2000–08, 1,234 in 2009–21.
- **checked** (code): the old R never had a real china_fdi control. `log_china_fdi_*` was constant 0 (`wb_data_prep.R:619-622`, CTRL_DROPPED "not built"), so the 3,683 estimate never paid for FDI coverage.
- **guess**: 3,250 vs the note's 3,463 is the status filter and the new sector/amount rules. Not reconciled.

Open checks / to-dos:
- Coauthor choice: china_fdi as NA→0 + dummy, left out for 2000–08, or the sample cut to 2009+.

## 2026-12-21 · wrap_up R cleaning (4c) · drops by source: scope vs WB data vs controls
Scratch run. Order: window → regional → status → sector → amount → outcome reasons → controls. Env uses `env_risk_esf` (A/B/C + ESRC mapped).
- **checked**: with status applied before sector/amount, status drops 1,615 and sector/amount drop only 38/93 (vs 172/169 in the old order). So most bad-sector and zero/NA-commitment projects are Dropped/Pipeline projects.
- **checked**: WB-data outcome drops: prep: no start document 1,628, start after board 131. impl: still open 539, no closing date 115, closing before board 18. env: no category or ESRC rating 1,989.
- **checked**: control drops (any NA, after the above): prep 7,105, impl 8,246, env 6,924 → kept 831 / 777 / 782.
- **guess**: the 539 still-open projects are not a data fault: their implementation time doesn't exist yet.

Open checks / to-dos:
- None new. The waterfall order is a presentation choice; per-rule counts change with order.

## 2026-12-21 · wrap_up R cleaning (4c) · control drops split by first failing control
`by_source` now splits the control step: each project is counted once, at the first group it fails, in the order China FDI → DSA → S&P → other 21 controls (`01_drop_log.R` CTRL_ORDER).
- **checked**: prep 4,356 / 1,971 / 760 / 18. impl 5,450 / 2,023 / 754 / 19. env 4,479 / 1,721 / 714 / 10. Every model still sums to 28,324, and kept is still 831 / 777 / 782.
- **checked** (scratch, reverse order with FDI last): prep S&P 2,346, DSA 2,801, WDI 821, UN ideal points 296, WGI 204, exports to China 111, V-Dem 95, ODA 52, FDI 378, UCDP 0. Order changes the story a lot. Most FDI-blocked projects also miss something else.
- **checked**: `any_only` can't be stacked as slices. It counts over all ok_all rows, outcome-NA projects included, and a project missing k controls appears in k "any" rows.

Open checks / to-dos:
- Slide must state the order rule. Use `what_if`/`toggles` (not these slices) for "what if we changed X".

## 2026-12-21 · wrap_up R cleaning (4c) · DSA and S&P cover different countries
- **checked** (prep pool after WB data, 7,936 projects): DSA levels High 855, In debt distress 229, Low 679, Moderate 1,100, NA 5,073.
- **checked** (same pool): both DSA and S&P 1,241 · DSA only 1,622 · S&P only 3,290 · neither 1,783. Requiring both keeps 1,241.
- **checked** (code): `dsa` is one 4-level column. 01_clean makes `dsa_moderate`/`dsa_high`/`dsa_distress` (Low = base) and `dsa_level` (NA as its own level).
- **guess** (general knowledge, not checked in data): DSA is the IMF–WB LIC framework rating of external debt distress risk, published for low-income countries only, from about 2005. So NA mostly means "not rated", not "data lost".
- **guess** (idea, user parked it): one "sovereign risk" control (DSA if rated, else S&P on a common scale) would leave only 1,783 with neither. The cross-scale mapping is a coauthor modeling choice.

Open checks / to-dos:
- Check the first year with a non-NA `dsa` in the data.
- Parked: raise the combined sovereign-risk idea with the coauthors only if they ask.

## 2026-12-21 · wrap_up R cleaning (4c) · outcome NA: raw null vs set NA by a rule
Pool after scope + sector + amount (9,695).
- **checked**: env outcome NA 1,989 = raw `envassesmentcategorycode` code F (financial intermediary, no A/B/C) 260 + raw H/U 41 + both raw env code and `esrc_ovrl_risk_rate` null 1,688.
- **checked**: impl "still open" 539 = raw `closingdate` present but after 2026-12-21 (532 Active, 7 Closed).
- **checked** (code): "start after board" 131 and "closing before board" 18 have raw dates. NA comes from the negative-duration rule.
- **checked**: by_source without china_fdi: impl in pool after WB data = 9,023 (9,826 − 38 − 93 − 18 − 115 − 539). I first gave 8,484, which subtracted 539 twice. That was wrong.
- **guess**: 7 Closed projects with a future closing date are a WB data error.

Open checks / to-dos:
- F (260): out of the env model by design, or its own level? A coauthor choice.

## 2026-12-21 · wrap_up R cleaning (4c) · env code H is ESF "High"
- **checked**: raw `envassesmentcategorycode` (all 28,324): A 1,349, B 6,519, C 7,343, D 60, F 363, H 1, U 54, NA 12,635. Raw `esrc_ovrl_risk_rate`: H 341, S 1,418, M 1,194, L 296, NA 25,075.
- **checked**: the one H is P168590 (approved 2020-05-18, no ESRC rating). The user pointed out that H = ESF High. `draft0.r` now takes ESF codes from the category column when ESRC is empty, so env with an outcome goes 7,706 → 7,707. P168590 is still dropped at controls: kept stays env 782 / no-FDI 1,178.
- **checked**: all 40 U projects in the clean pool were approved 2001–2015, so they're pre-ESF. U is not an ESF level.
- **guess**: U could mean "unclassified" under the old safeguards. Not verified.

Open checks / to-dos:
- Find a WB definition for U and D.
- Which ESRC vintage the API reports (ratings can change over a project's life).

## 2026-12-21 · wrap_up R cleaning (4c) · profile of date-dropped projects
Pool: ok_all (9,695).
- **checked** no start doc 1,628: none has any PID/PAD date (first or last). 1,614 Closed. Share by approval band: 352/2,053 (2000–05), 651/2,555 (06–10), 538/2,346 (11–15), 87/2,741 (16–21).
- **checked** start after board 131: 122 PID, 9 PAD. Gap (start − board) quantiles 1 / 14 / 53 / 266 / 667 / 2,617 days (min / p25 / median / p75 / p90 / max). First doc type: pid 111, pid_isds 5, prog_id 6.
- **checked** no closing date 115: 108 Closed, 7 Active. Closing before board 18: all Closed, gaps 23–1,163 days.
- **checked** still open 539: 521 approved 2016–21, 18 in 2011–15. Planned close 2026–2033, median 2027.
- **guess**: missing PID/PAD may come from instruments with other document names (DPO Program Document, AF Project Paper).

Open checks / to-dos:
- Add the lending instrument to the export (or look it up) and cross-tab it with "no start doc".
- Check whether the long start-after-board gaps (> 1 year) point to restructuring documents.

## 2026-12-21 · wrap_up FDI note · eight China FDI options
Script: `present/2026-12-21-handoff/fdi_note/fdi_options.R` (reuses the 01_drop_log.R rules). Output: `fdi_options.xlsx`.
- **checked** kept prep/impl/env: A baseline 831/777/782 · B reported only 363/377/365 · C mainland 816/758/767 · D mainland reported 615/608/597 · E no derived zeros 831/777/782 · F 0+dummy 1,209/1,249/1,178 · G none 1,209/1,249/1,178 · H from 2009 831/777/782.
- **checked** (ok_all pool, 9,695): A coverage 42.7% (0% in 2000–08, 66.6% in 2009–21). 195 zeros, 98 negatives (net positions), median $387.5M.
- **checked**: B equals A wherever B has a value. C vs A: corr 0.888, 38% identical. In H, FDI still drops 1,653 prep projects.
- **checked**: E removes 83 derived zeros but changes no kept count.

Open checks / to-dos:
- Negative and zero stocks (293 projects) need a transform choice in the regression script (log drops them).
- Pre-2009 source (MOFCOM from 2003, UNCTAD 2001–12) is still unchecked.

## 2026-12-21 · wrap_up R cleaning (4c) · S&P/DSA carry-forward does nothing now
- **checked**: in the current ctrl_cy (2000–2025, 179 countries), S&P has 262 NA country-years after a country's first rating. All are 2024–25, because the S&P source ends in 2023. DSA has 0.
- **checked**: so carry-forward gives 0 in-scope projects a value, and the "s&p: carry forward" toggle is +0 in every model.
- **guess**: December's carry-forward recovered 1,627 S&P cells because regression5's older S&P table had gaps that the current table doesn't.
- Built: `sp_cf_num` / `sp_cf_age` in draft0.r (forward only, no max gap, December rule), plus one toggle kept as a record.

Open checks / to-dos:
- None. If the window ever extends past 2023, carry-forward starts to matter.

## 2026-12-21 · wrap_up R cleaning (4c) · one env scale everywhere
- Decision (user): Safeguards A=3, B=2, C=1; ESF H=3, S=2, M=2, L=1. S was 3 before; "S could be 3" is left to the coauthors.
- **checked**: ESF-filled in-scope projects: H→3 54, S→2 347, M→2 223, L→1 65. The counts of projects with an outcome don't change (7,707), only their values.
- **checked**: `MODELS$env` is now `env_risk_esf`, so the env baseline is 782 in toggles, bundles, any_only and by_source alike. The old "env: ESF mapped" toggle is replaced by "env: A/B/C only" (782 → 569, −213). Harder-stats bundle env final: 6,787.
- Earlier entries that say "H/S=3" describe the old mapping.

Open checks / to-dos:
- Coauthors: S = 2 or 3.

## 2026-12-21 · wrap_up codebook · correction: lending instrument and missing start docs
Corrects the 2026-12-21 "profile of date-dropped projects" entry.
- **checked** The export does have `lendinginstr`. The open to-do "add the lending instrument" in that entry was wrong.
- **checked** Share of the ok_all pool (9,695) with no start doc, by instrument:
  - Technical Assistance Loan 390/478 (82%)
  - Emergency Recovery Loan 94/270 (35%)
  - Specific Investment Loan 250/1,168 (21%)
  - Investment Project Financing 665/5,934 (11%)
  - Development Policy Lending 101/1,016 (10%)
- **checked** `pp` in the document families is Procurement Plan, not Project Paper. So the earlier guess "AF Project Paper" is not a document type we hold.
- **guess** TA and emergency loans skip the usual PID → PAD path. Not checked against WB operational policy.

Open checks / to-dos:
- Coauthors: report the drop by instrument, or add instrument fixed effects?
- Check whether TA loans with no start doc have other document types (e.g. ISR only).

## 2026-12-21 · wrap_up export promotion · document pull provenance
- **checked** `wds_documents_raw.pkl` was created 2026-12-10 09:35 and last saved 2026-12-21 00:26. It covers 28,324 projects and 454,010 document links, which equals the `project_document` row count. `document` has 444,602 rows, last written 2026-12-21 00:37:02.
- **checked** I added `load_log` row 14 by hand on the user's ask: `wb_wds_documents`, as_of 2026-12-10, 444,602 rows, loaded_at 2026-12-21 00:37:02.
  - as_of is the date the cache started, so it is the oldest possible vintage.
  - A project's document list is as of whenever that project was first fetched. Fetches ran from 2026-12-10 to 2026-12-21, and per-project fetch dates were not kept.
- **checked** `database/export/main.py` reproduces `2026-12-21-0624-project_document_regression.xlsx` cell for cell on all three sheets.

Open checks / to-dos:
- `document_pull` does not write `load_log`, so row 14 is lost on the next `build_db.ps1`. The loader needs a `build_load_log` step like `country_project` has.
- `REFETCH=False` means an older project's document list never refreshes. Decide on a refetch policy before the next vintage.

## 2026-12-21 · wrap_up codebook · value ranges in the frozen export
Source: `2026-12-21-0624-project_document_regression.xlsx`, read with pandas (min/max and category counts per column). These numbers fill "Values/range" in `codebook_internal.docx`.
- **checked** `sector_{k}_name` has 17 distinct names, but several are the same sector under two spellings: "Agriculture, Fishing and Forestry" (5,031 slots) vs "Agriculture, Fishing, and Forestry" (329); the same comma split for Water… (3,027 / 242) and Industry… (3,205 / 308). There are also old/new name pairs: "Energy and Extractives" (3,549) vs "Energy and Mineral Resources" (343), and "Information and Communications Technologies" (1,186) vs "Digital Development" (159), plus "Social Sustainability and Inclusion" (252).
  - **guess** These are WB taxonomy versions, not different sectors. If so, one project could hold the "same" sector in two slots, and `is_infra` could differ between spellings.
- **checked** `sector_1_pct` and `sector_total_pct` reach 153; `total_infra_pct` reaches 102.
- **checked** `curr_project_cost` max is 199,999,996,000 (looks like a placeholder); `grantamt` max is 44.3 bn and `curr_total_commitment` max is 55.3 bn.
- **checked** `exports_to_china_usd` min is 1 US$ (project sheet); `trade_pct_gdp` min is 0.
- **checked** `s_p` and `moody` have identical counts grade by grade (e.g. B+ = B1 = 1,202), which confirms one `rating_id` is shown on three scales. `moody` has no grade for D, so it is blank in 32 project rows where `s_p` = D.
- **checked** `lendinginstr` has 18 values, including `UNIDENTIFIED` (92).

Open checks / to-dos:
- Query `major_sector` for the variant spellings: do they share `is_infra`? Should they be merged at insert?
- Look up the project behind `curr_project_cost` = 199,999,996,000 and the 1 US$ export value.
- Check which projects have `sector_total_pct` > 100 (R already drops "over").

## 2026-12-21 · wrap_up codebook · correction: sector names are two taxonomies
- **checked** The sector-name pairs in the entry above are intentional, not stray spellings. `database/insert_sql/project_sector/config.py` maps old WB sector labels to FY17 names (no Oxford comma) and newer labels to the 2025 names (Oxford comma; renames such as "Energy and Mineral Resources" and "Digital Development"; new "Social Sustainability and Inclusion"). The user confirmed this is the post-2024 WB naming.
- **checked** `is_infra` is the same within each pair: Agriculture 0/0, Water 1/1, Industry 0/0, Energy 1/1, ICT / Digital Development 1/1. This replaces the earlier **guess** that it could differ.

Open checks / to-dos:
- If R uses `sector_k_name` as a factor (e.g. sector fixed effects), each pair becomes two levels. Decide whether that's intended.

## 2026-12-21 · wrap_up codebook · sector taxonomy pairs: closed
- **user decision** The 2025-taxonomy sector names don't need merging with the FY17 names in R: the user says those projects never fall in the 2000–2021 sample window. Not checked against the data.

Open checks / to-dos:
- None, unless the sample window moves past 2021.

## 2026-12-21 · wrap_up codebook · env category D and U
- **checked** (frozen export) D: 60 projects, approved 1989–2002, 49 of them in 1989–1993; 38 Dropped, 22 Closed; none has an ESRC rating. Only 2 (approved 2002) fall in the 2000–2021 window.
- **checked** (frozen export) U: 54 projects, approved 1998–2016 (spread across the years); 50 Closed, 4 Dropped; none has an ESRC rating.
- **checked** (web) Category D comes from OD 4.00 Annex A (Oct 1989), which screened projects into A–D. The April 1993 revision (OD 4.01) eliminated D and the combined A/D and B/D categories (World Bank EA Sourcebook, Update 1, iaia.org/pdf/EA_Sourcebook/Chapter_1/Update_1.pdf). The approval years fit that.
- **guess** D meant "environmental project" (environmental improvement is the main aim). That's from memory; no source found yet.
- **not found** No World Bank source for U. The user believes it is "unknown". The 1992 Monthly Operational Summaries show "To Be Determined" for categories still pending, but that isn't a source for the code U.

Open checks / to-dos:
- Get the OD 4.00 Annex A wording for D (EA Sourcebook Vol. I, Technical Paper 139).
- U: ask the WB Projects API team, or leave it as "not documented".

## 2026-12-21 · wrap_up codebook · grantamt is bigger than the lending columns
- **checked** Max `grantamt` is 44.29 bn (P178946, UKR, 2022, "Public Expenditures for Administrative Capacity…", Grants), against max IBRD 5.22 bn and max IDA 5.80 bn. That same project also carries the IBRD and IDA maxima, so `curr_total_commitment` = 55.31 bn. P509232 (UKR, 2024) has 15.0 bn.
- **checked** 34 projects have `grantamt` > 1 bn (14 IBRD-type, 14 Grants, 5 IDA, 1 Other); the p99 is 300 mn. 280 projects have `grantamt` > `curr_project_cost`.
- **checked** Some large grants sit on IBRD loans: Eskom P116410 (IBRD 3.75 bn, grant 5.375 bn), Istanbul rail P509952 (IBRD 2.0 bn, grant 4.75 bn).
- **checked** In the samples: in scope (9,695), 15 have `grantamt` > 1 bn and 306 have grant > IBRD + IDA. Kept with all controls, none has `grantamt` > 1 bn; grant > IBRD + IDA for 20 (prep), 12 (impl) and 20 (env); grant > project cost for 5, 6 and 7.
- **guess** `grantamt` includes donor and trust-fund money that the Bank administers (e.g. the Ukraine budget-support vehicles), and possibly co-financing. It isn't only the Bank's own grants. Not confirmed from WB documentation.

Open checks / to-dos:
- Find the WB API definition of `grantamt`.
- Decision for the coauthors: keep `curr_total_commitment` = IBRD + IDA + grant (current), or use IBRD + IDA (+ IDA grants only) as the size control.
