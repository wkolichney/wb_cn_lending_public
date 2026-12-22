# How to run

Rebuilds everything from the raw sources: the database, then the regression export, then the R cleaning and drop log.
Each script checks itself and stops at the first failed check.
**If you only have the export xlsx, start at step 4.**

## Before you start

**Software**
- MySQL 8.0, with `mysql` on PATH (built on 8.0.45).
- Python 3.14 with pandas, numpy, sqlalchemy, pymysql, python-dotenv, requests and openpyxl.
- R 4.6 with tidyverse, readxl and writexl.

**Paths to change for your machine.** These are hard-coded to the original laptop:
- `ROOT_PATH` in each `database/insert_sql/*/config.py` and in `database/export/config.py`
- `ROOT` at the top of each R script
- `$py` (the Python path) in `build_db.ps1`

**`.env` in the repo root.** Both values are SQLAlchemy URLs:
```
SQL_CON=mysql+pymysql://<user>:<password>@localhost/wb_proj_doc
SQL_CON_TEST=mysql+pymysql://<user>:<password>@localhost/wb_proj_doc_draft
```
Each `config.py` has `DB_TARGET = "real"` or `"test"`, which picks one of the two.

**Files to place by hand.** The scripts can't download these. They go in `dataset/import/manual/`:

| File | Source |
|---|---|
| `V-Dem-CY-Core-v16_csv/V-Dem-CY-Core-v16.csv` | V-Dem v16 |
| `ucdp/UcdpPrioConflict_v26_1.csv` | UCDP/PRIO Armed Conflict v26.1 |
| `un_voting/AgreementScores.csv` | Bailey, Strezhnev & Voeten v39.0 (Harvard Dataverse) |
| `debt_data_portal_datasets.xls` | IMF LIC DSA, via the Debt Justice data portal |
| `ratings.xlsx` | S&P / Moody's / Fitch, EIU. **Restricted: never commit, never share** |
| `country_alternate.csv` | the repo's country-name crosswalk |

Every other source is pulled from an API in step 2.

## 1. Database login (once)

```powershell
.\setup_db_user.ps1
```
Creates the MySQL user `wbloader`, limited to `wb_proj_doc`, and saves its login as `wbdb`, so no password sits in any script. It asks for your MySQL root password once. Safe to rerun.

## 2. Build the database

```powershell
.\build_db.ps1                                   # create tables, then run all 12 loaders
.\build_db.ps1 -Step insert -Only vdem,un_voting # rerun some loaders
```
- Recreating the tables empties them, `load_log` included.
- Loaders run in a fixed order: project and country first, then sectors, documents and the country-year sources.
- Each loader writes a row to `load_log` (source, as-of date, file, row count).
- API pulls are cached in `dataset/import/api/_cache/`. Delete a cache file to pull fresh data.
- **The document pull is slow.** The first run calls the World Bank Documents API once per project, which takes hours. A rerun only retries projects that failed.
  - To refetch every project, set `REFETCH = True` in `database/insert_sql/document_pull/config.py`.
  - `document_pull` doesn't write to `load_log` yet; its row was added by hand. See "Known gaps" below.

Check what loaded, and when:
```powershell
mysql --login-path=wbdb -D wb_proj_doc -e "SELECT source, as_of_date, row_count, loaded_at FROM load_log;"
```
The 2026-12-21 build has 28,324 projects.

## 3. Export for R

```powershell
.\build_db.ps1 -Step export          # or: cd database\export; py main.py
```
Writes `dataset/export/<YYYY-MM-DD>-project_document_regression.xlsx` with three sheets:

| Sheet | One row is | Key | 2026-12-21 size |
|---|---|---|---|
| `project` | a WB project, with its controls merged on (iso3, approval_year) | `project_id` | 28,324 × 136 |
| `ctrl_cy` | a country-year | `iso3`, `year` | 4,654 × 40 |
| `steel` | a year | `year` | 36 × 3 |

- **What it does:** pivots and merges only. It never drops rows, filters dates or fills gaps; R does all of that.
- **Overwrites:** it refuses to replace an existing file. A second run on the same day stops; delete the old file on purpose, or use `--out <path>`.
- **`--compare`:** diffs the result cell by cell against the frozen file (`FROZEN_PATH` in `database/export/config.py`).
- Not part of `.\build_db.ps1` with no arguments.

## 4. R cleaning

```powershell
Rscript r_code/new/01_clean.R
```
- **Reads:** the export xlsx (`FILE_PATH` at the top). It's set to the frozen file `2026-12-21-0624-project_document_regression.xlsx`; point it at a new export if you have one.
- **Writes** to `dataset/export/`:
  - `2026-12-21-reg_flagged.rds`: all rows, plus every flag and every built column.
  - `2026-12-21-reg_clean.rds`: only the rows that pass every sample rule.
- **What it does:** sample flags, durations, the env outcome, fallbacks and the variant columns.
- **Check:** 28,324 rows in, 9,695 in scope.

## 5. Drop log, charts and FDI options

```powershell
Rscript r_code/new/02_drop_log.R                          # -> dataset/export/2026-12-21-r_drop_log.xlsx
Rscript r_code/new/03_drop_viz.R                          # -> present/2026-12-21-handoff/fig/*.png
Rscript present/2026-12-21-handoff/fdi_note/fdi_options.R # -> present/2026-12-21-handoff/fdi_note/fdi_options.xlsx
```
- **Order:** run 02 before 03, because 03 reads 02's xlsx. `fdi_options.R` reruns 02's rules itself and only needs step 4's rds.
- **Check:** projects kept with every control are 831 (prep), 777 (impl) and 782 (env).
- **Excel:** close the output xlsx first, or the write fails with "Permission denied".

## 6. Codebook numbers (optional)

```powershell
Rscript workbench/wrap_up/pipeline/codebook/avail.R   # -> workbench/wrap_up/pipeline/codebook/_out/avail.json
```
N, % non-missing and year range for each column: the numbers for the codebook's availability table.
The codebook itself, `workbench/wrap_up/after/codebook.docx`, is edited by hand.

## Known gaps

- **Hard-coded date:** output names and `DATA_DATE` in the R scripts say 2026-12-21. Projects still open on that date get no duration.
- **Documents `load_log` row:** added by hand (as of 2026-12-10, when the document cache was started). The next `build_db.ps1` drops it, because `document_pull` doesn't write one.
- **No regressions:** the models aren't in this chain yet
- **Decisions:** what each rule does and why is in `docs/decision/variable.md`.
