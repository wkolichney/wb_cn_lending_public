# Task: build the sector crosswalk tables (CSV seeds -> MySQL)

## Goal

Replace the nested Python dicts that map World Bank sector labels to the June 2025 sector taxonomy with a set of CSV tables. The tables must record three things separately:

1. **What the documents say:** code lists and published crosswalk weights, each with a page number.
2. **What the data contains:** the exact sector labels in the World Bank export.
3. **What we decided and why:** the mapping actually used, with a one-sentence rationale and links to the evidence.

The CSV files are the master copy. They live in the repo, get loaded into MySQL, and the sector pipeline reads from MySQL. The Python dicts are retired, or generated from the CSVs.

Sectors only (not themes).

## Inputs

| Key | Document | Local file(s) | Notes |
|---|---|---|---|
| T25 | The World Bank Sector Taxonomy, June 2025 | `world_bank_sector_taxonomy_june_2025.txt` | Current 3-letter codes (AAX, AAH, ...). Official text file. hdl.handle.net/10986/43945 |
| T16 | Sector Taxonomy and definitions, Revised July 1, 2016 | `new_sector_taxonomy_and_definitions_2017.txt`, `NewSectorTaxonomyanddefinitions.pdf` | FY17 2-letter codes with definitions. **Document date is 2016-07-01** even though the file name says 2017. Text made with PyMuPDF. |
| X17 | Sector and Theme Operational Coding Remap, v. 22-Feb-17 | `sector_and_theme_operational_coding_remap.txt`, `SectorandThemeremapv2crosswalk.pdf` | Old-code list (pp. 7–9), FY17 code list (pp. 4–6), remap weights (pp. 2–3). Text made with PyMuPDF. |
| SSIU07 | Sector Strategy Implementation Update: Third Review, Annex B | `sector_strategy_implementation_update_third_review.txt` | Dec 20, 2007. 2002-era sector code list on **p. 123**. |
| AR01 | World Bank Annual Report 2001, Table 1.1 | `world_bank_annual_report_2001.txt` | Pre-2002 major sectors (17), p. 26. No sub-sector codes. |
| WBX | World Bank Projects export | `dataset/import/api/wb_project.xlsx`, sheet `Sectors` (`skiprows=1`) | "data as of 11/26/2026". Columns: Project ID, Major Sector, Sector, Sector Percent. |
| — | Transcribed X17 remap weights | `workbench\2026-12-15-project_sector\research\code_edge_x17.csv` | Already done: 73 old codes, 86 rows, weights sum to 100 per old code. Typed from the PDF page images because pp. 2–3 are images and did not extract to text. Spot-check against the PDF. |
| — | Current crosswalk and pipeline | `rename_sub_sector2.py` (`RENAME_SUB_SECTOR2`), constants module with `RENAME_MAJOR_SECTOR_DICT`, `project_sector_crosswalk.py` | Source for porting mappings, and the baseline to reproduce. |

## Rules

- **Never edit raw labels.** Keep the exact strings from the export, trailing spaces included, and derive cleaned versions in separate columns.
- **Page numbers are printed page numbers**, not PDF page indexes. T16 has a cover, pp. i–iii, then pp. 1–36. The PyMuPDF text files keep each printed page number on its own line at each page break.
- **Don't guess silently.** If a name match is uncertain, set `match_type = 'inferred'` and add a note. Unsure mappings get `method = 'judgment'` with a rationale. Make a list of anything you can't settle and leave it for the user.
- **Evidence text is a short paraphrase** (one sentence) plus a page number. No long quotes.
- **Don't change any mapping in `RENAME_SUB_SECTOR2` without listing it** in the change report (see final checks).
- **Environment:** Windows, Python 3.12 (may move to 3.14), pandas 2.2. Avoid `pd.NA` in object columns that get compared (pandas < 3 raises "boolean value of NA is ambiguous"). Use NaN/None and compare on filled strings.
- Don't put database credentials in any committed file.

## Suggested layout

```
workbench/2026-12-15-project_sector/research/data/
  source.csv
  taxonomy.csv
  sector_code.csv
  code_name.csv
  code_edge.csv            <- code_edge_x17.csv rows + inferred rows
  data_label.csv
  label_code_match.csv
  label_mapping.csv
  evidence.csv
  mapping_evidence.csv
workbench/2026-12-15-project_sector/research/code/
  build_*.py               <- scripts that generate the script-built CSVs
  load_crosswalk.py        <- CSV -> MySQL
docs/decisions.md          <- dated log of judgment calls
```

Adjust paths to fit the existing repo.

## Tables

**source**: `source_id` (PK: T25, T16, X17, SSIU07, AR01, WBX), `title`, `publisher`, `version_date`, `original_url`, `local_file`, `text_method` (`official txt` | `PyMuPDF <version>` | `n/a`), `notes`.

**taxonomy**: `taxonomy_id` (PK), `label`, `period_note`, `defining_source_id`.
| taxonomy_id | Code list from | Covers |
|---|---|---|
| WB_PRE2002 | AR01 Table 1.1 | Major sectors only; no published codes |
| WB_2002 | SSIU07 Annex B p. 123 | 2002-era codes (TA Roads and highways, LD Power, WS Sewerage, FE Micro and SME finance, ...) |
| WB_PRE2016 | X17 old-code list pp. 7–9 | Codes the remap starts from (TI, LR, FH/FI, ...) |
| WB_FY17 | T16 + X17 new list pp. 4–6 | FY17 codes |
| WB_2025 | T25 | Current codes |

**sector_code**: PK (`taxonomy_id`, `code`), `level` (1 = major, 2 = sector), `parent_code` (the major's code), `code_is_synthetic` (true only for WB_PRE2002, where you make up slugs like `PRE2002_ECONOMIC_POLICY` because no codes were published).

**code_name**: `taxonomy_id`, `code`, `source_id`, `name_as_written`, `locator`. One row per document per code. T16 and X17 spell some FY17 codes differently; keep both. Examples: SA is "Social Protection" (T16) vs "Social Support" (X17); EW is "Workforce Development and Vocational Education" (T16) vs "Workforce Development/Skills" (X17).

**code_edge**: `from_taxonomy`, `from_code`, `to_taxonomy`, `to_code`, `weight`, `edge_type` (`published` | `inferred`), `source_id`, `locator`, `rationale`. Weights per from-code sum to 100.
- Published: the X17 rows (from `code_edge_x17.csv`, WB_PRE2016 -> WB_FY17).
- Inferred: WB_2002 -> WB_PRE2016 (e.g., TA -> TI, LE -> LR, FE -> FH/FI) and WB_FY17 -> WB_2025 (e.g., FL -> FFL, CI -> DDI, LC -> LLZ). Cite the target code's definition page in T25 (or X17/T16) as `source_id`/`locator`. Each needs a one-line rationale.

**data_label**: `label_id` (PK), `raw_label`, `clean_label` (strip a leading `FY17 - ` and surrounding whitespace; **keep** `(Historic)`), `prefix` (`FY17` | `Historic` | `none`), `label_kind` (`sector` | `major`), `source_id` = WBX, plus `n_rows`, `n_projects`, `min_approval_year`, `max_approval_year`. Approval year comes from the `World Bank Projects` sheet, `Board Approval Date`.

**label_code_match**: `clean_label`, `taxonomy_id`, `code`, `source_id`, `match_type` (`exact` | `normalized` | `inferred`), `reviewed` (bool), `note`. This is what "name found in which document" means. Generate it by matching `clean_label` against `code_name.name_as_written`:
- `exact` = identical after trimming;
- `normalized` = equal after lowercasing and removing punctuation, hyphens and "- ";
- anything else proposed is `inferred` and needs review.

A label can match several documents (e.g., "Railways").

**label_mapping**: `mapping_id` (PK), `clean_label`, `code_2025` (null when `method = 'no_code'`), `weight` (per label sums to 100), `method` (`chain` | `direct` | `judgment` | `no_code`), `overrides_chain` (bool, **computed**, see step 7), `rationale`. Keyed on `clean_label`, not raw label.

**evidence**: `evidence_id` (PK), `source_id`, `locator`, `claim` (one-sentence paraphrase).

**mapping_evidence**: `mapping_id`, `evidence_id`, `role` (`supports` | `contradicts` | `context`). Many-to-many: one passage (e.g., X17's "rules of thumb" disclaimer, p. 1) supports many mappings.

## Steps

1. **source.csv, taxonomy.csv.** Write by hand from the tables above.
2. **sector_code.csv + code_name.csv.**
   - Parse the code lists from T25, T16 (TOC pp. i–ii plus definitions), and the X17 old (pp. 7–9) and new (pp. 4–6) lists.
   - Enter SSIU07 p. 123 by hand (one page).
   - Enter the AR01 major sectors with synthetic codes.

   Check: X17's old list has exactly the 73 from-codes in `code_edge_x17.csv`. Every `to_code` exists in WB_FY17.
3. **code_edge.csv.** Copy in `code_edge_x17.csv`, then add the inferred edges.

   Check: weights per from-code sum to 100. Every code referenced exists in `sector_code`.
4. **data_label.csv.** Generate from the export.

   Expected: 257 distinct sector labels, 37 major-sector labels. Stripping `FY17 - ` gives 208 distinct sector `clean_label`s, with no two raw labels that share a `clean_label` mapping to different codes in `RENAME_SUB_SECTOR2`. 8 labels have a trailing space.
5. **label_code_match.csv.** Generate, then list every `inferred` row and every label with no match at all for review.
6. **label_mapping.csv + evidence.csv + mapping_evidence.csv.**
   - Port every entry of `RENAME_SUB_SECTOR2` (each label's `[[code, name, weight], ...]` rows). Comments in that file give the reasoning: turn them into `rationale` and evidence links.
   - Entries whose code is `'remap'` become `method = 'no_code'`.
   - `(Historic)Privatization` appears in two buckets (BBX -> BBZ, YYX -> YYZ). The pipeline currently uses BBZ for all rows. Keep BBZ and log it.
   - Also map major labels from `RENAME_MAJOR_SECTOR_DICT` (`label_kind = 'major'`), for before/after comparisons only.
7. **Compute `overrides_chain`.** For each label, follow label -> `label_code_match` -> `code_edge` (multiplying weights along the path) -> WB_2025, and compare with `label_mapping`. `overrides_chain = true` where they differ, or where no documented path exists and the mapping is judgment. Output the list of overrides with rationales: that list is the paper's Appendix B judgment table.
8. **Loader + pipeline.** Write `load_crosswalk.py` (CSV -> MySQL; idempotent: truncate and reload). Change `project_sector_crosswalk.py` to build its crosswalk from `label_mapping`, merging on `clean_label` derived from `Sector`, instead of from `RENAME_SUB_SECTOR2`.

## Final checks (all must pass)

- `sql_sector_df` reproduces the current run (`IMPUTE_ZERO_PCT = True`): **23,377 projects, 57,987 input rows, 58,154 output rows**. Lineage change counts:
  - same: 56,998 rows
  - no new code: 1,591 rows
  - gained major: 211 rows
  - moved major: 5 rows

  Any difference must be explained by a mapping change listed in the change report.
- Every `label_mapping` label's weights sum to 100. Every label in the export has a mapping. Every `code_2025` exists in WB_2025.
- **Change report:** a short markdown list of every mapping that differs from `RENAME_SUB_SECTOR2`, with the reason.

## Known facts about the data

- **`FY17 - ` prefix = coded in the FY17 taxonomy, not approved in FY17.** It appears on projects approved 1982–2027. The World Bank retrofitted pre-2016 data (X17 disclaimer, p. 1).
- **`(Historic)` labels** are on projects approved 1947–2011 (median 1981). They are the pre-2002 classification. AR01 confirms the major sectors. No official sub-sector code list was found, so these mappings are judgment.
- **Unprefixed labels are a mix:**
  - 2025 names (83% of rows for projects approved 2024+);
  - 2002-era names matching SSIU07 (e.g., Roads and highways, Sewerage, Power, Renewable energy, Media, Postal services, Animal production, Agro-industry);
  - a few FY17 names with no prefix (e.g., "Other Energy and Extractives" on 1987–91 projects).
- **The 2002 and pre-2016 code lists differ** (TA vs TI roads; LE vs LR renewables; FE vs FH/FI micro/SME finance). "Power" (LD) and "Sewerage" (WS) have no X17 row, so their chain needs inferred edges.
- **X17 WD (Flood Protection) -> WZ 70 / TZ 15 / BZ 15.** An earlier OCR misread BZ as "RZ". Comments in `rename_sub_sector2.py` say "RZ is not a code": that is wrong. Fix the comment.
- **6,227 projects have all sector percents = 0** (451 approved 2000+). The pipeline's `IMPUTE_ZERO_PCT` handles them; this is not a crosswalk issue.

## Open decisions: ask the user, don't decide

1. **Flood protection:** keep WWW 100 (T25's Water Resources covers flood control; WWW didn't exist in 2017) or follow X17 (WWZ 70 / TTZ 15 / BBZ 15)?
2. **Secondary Education (FY17 ES):** stay `no_code`, or split EEJ 50 / EEU 50 (lower and upper secondary; follows X17's "distribute evenly" rule)? Affects 634 rows.
3. **Other social services** (kept in HHG, but X17 JB -> SA) and **Compulsory pension and unemployment insurance** (kept in BBZ, but X17 BE -> SG): keep as overrides?
4. Anything step 5 or step 7 surfaces.