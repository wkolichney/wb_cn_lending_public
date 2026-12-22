# vdem

**What it is:** V-Dem country-year scores (all 0-1): democracy (`v2x_polyarchy`, `v2x_libdem`) and public-sector corruption (`v2x_pubcorr`). One file, one table.

## What went wrong last time

1. **Democracy came from Polity5, which ends in 2018.** Every 2019-2021 project lost its democracy score and dropped. It was the single biggest control loss (770 rows). *(November null review)*
2. **Polity skips small countries** (under 500k people) and codes Bosnia as -66, which means no score. *(November null review)*
3. **Serbia 2000-05 was lost** because Polity calls it "Yugoslavia" / "Serbia and Montenegro" and the name match failed. *V-Dem uses SRB all the way through. (checked: SRB 2003 has a value)*
4. **Two loaders for one file.** Corruption came from V-Dem and democracy from Polity, through two scripts and two tables. *Now one loader writes one `vdem` table.*
5. **`database/create_sql/democracy.sql` only has `v2x_polyarchy`**, but the memo names `v2x_libdem`. *Now both are loaded.*

## Still true (not a bug, a coverage limit)
V-Dem doesn't cover 17 micro-states in our list (Tonga, Samoa, Grenada, St Lucia, Tuvalu…). *(checked)* Those countries have no democracy or corruption value whatever we do.

## Open decisions
- **Coauthors:** polyarchy or libdem in the model?
- Once `vdem` is promoted, retire `democracy.sql`.

## Run
- Pipeline: `py workbench/vdem/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/vdem/answer_key/grade.py`
