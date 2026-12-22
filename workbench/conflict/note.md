# conflict

**What it is:** armed conflicts by country-year, from the UCDP/PRIO Armed Conflict Dataset v26.1. Only **active** conflicts are listed (25+ battle deaths a year), so a country-year with no row had no conflict. The export turns "no row" into 0.

## What went wrong last time

1. **Russia and Yemen became peace years.** UCDP writes "Russia (Soviet Union)" and "Yemen (North Yemen)". Neither was in the name fixes, so the merge dropped them, and the export wrote 0 for Russia 2000-20 and Yemen 2008-21. These are wrong values, not nulls, so nothing in the regression showed it. *(November null review)* *Now: RUS has 21 conflict-years and YEM 14 in 2000-2021. (checked)*
2. **Unmatched names were only written to a CSV, and the script kept going.** *Now any unexpected unmatched name stops the pipeline. Only the US and UK may drop (not borrowers).*
3. **The 0 rule depends on matching.** "No row = 0" is right only if every borrower's name matched. One silent miss means fake peace. *The loader now guarantees the match.*
4. **The comma split was never checked.** *Now the pipeline checks the number of location names equals the number of `gwno_loc` codes on every row.*

## How the export should use it
Collapse to one row per (iso3, year): `num_conflicts`, `war` (any `intensity_level = 2`), `intrastate` (`type_of_conflict` 3 or 4). Left join, then fill **only these columns** with 0.

## Open decision
- Interstate conflicts list every country involved in `location`. Should a country fighting abroad count as "in conflict"? (Coauthor call. Currently yes, as before.)

## Run
- Pipeline: `py workbench/conflict/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/conflict/answer_key/grade.py`
- Raw file (downloaded 12/19/2026): `dataset/import/manual/ucdp/`
