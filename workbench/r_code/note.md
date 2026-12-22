# r_code: deliverable 2 (R file on non-statistical cleaning / null handling)

**Scope, as small as it can be:** read the regression file, fix types, handle nulls, write it back out. That's all. What the coauthors' R does with it afterwards is theirs.

## In
1. Read `project_document_regression#.xlsx`.
2. Types: dates as dates, amounts as numeric, `dsa` and the env category as factors.
3. Null handling, per the table below. Nothing else is filled.
4. **No row is ever dropped.** Check `nrow(in) == nrow(out)` and stop if not. *(Silent drops are why the drop table took months.)*
5. Write the cleaned file, plus a one-table null report (column, n_null before, n_null after).

## Out (not this file's job)
- Filters (year window, PID, amounts): the coauthors' model code.
- Logs, `asinh`, lags, Bartik, models: the coauthors' model code.
- Derived variables (trade % GDP with the BoP fallback, WGI 2001 mean, ODA % GDP): the **Python export**, where they're tested.
- The ESF → A/B/C mapping: a coauthor decision.

## Null table

| variable | what NA means | R does | status |
|---|---|---|---|
| `num_conflicts`, `war`, `intrastate` | no active conflict that year | 0 | safe: the loader stops if any borrower name fails to match |
| `dac_oda_*` | no ODA received (non-eligible) | 0 | Yacine confirmed 12/4; **open:** only for non-eligible countries? |
| `dsa`, `rating_id` | not assessed / not rated | leave NA | **open (coauthors):** "not rated" category? never 0, never "Low" |
| `china_fdi_*` | no source before 2009, or not reported | leave NA | never 0 (last time 0 made it a constant) |
| everything else | unknown | leave NA | |

## Done when
- One R file under 100 lines that runs top to bottom on the new regression file.
- Its null report matches the Python export's null counts (before) and the table above (after).

## Run
`Rscript workbench/r_code/draft/clean.R`
