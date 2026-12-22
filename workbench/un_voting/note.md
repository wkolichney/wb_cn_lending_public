# un_voting

**What it is:** UN General Assembly voting alignment with China and with the US, per country-year: `agree` (share of matching votes) and `ideal_point_distance`. Source: Bailey, Strezhnev & Voeten, Harvard Dataverse.

## What went wrong last time

1. **`dropna()` on every column.** Tajikistan 2001 has an `agree` score but no distance, so the whole row was deleted. *(checked: 2 such rows)* *Now rows with a null are kept.*
2. **Samoa lost.** The COW→iso3 map was read from the `ccode1` side of the dyads file only, and Samoa (990) only appears on the `ccode2` side. *(checked)* *Now both sides are read.*
3. **Serbia lost.** COW 345 is coded `YUG` in every year, including after Serbia became Serbia, and `YUG` isn't in our country list. *(checked)* *Now recoded to SRB. That's a judgment call; see config.*
4. **"Unsure what IdealPointDistance is"** (old code comment). It was loaded without knowing what it measured. *The worksheet asks you to explain it.*
5. **Duplicate inserts.** The old loader never cleared its table, so a re-run doubled every row. *Now DELETE + INSERT in one transaction.*

## Still true
- China vs itself has no dyad, so Chinese projects get no value. Coauthor call: drop China as a borrower or set a fixed value.
- Kosovo isn't a UN member, so it has no rows. Palestine and American Samoa have none either. *(checked)*

## Run
- Pipeline: `py workbench/un_voting/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/un_voting/answer_key/grade.py`
- Raw files (downloaded 12/19/2026, Dataverse version 39.0): `dataset/import/manual/un_voting/`
