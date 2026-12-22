# china_steel

**What it is:** China's crude steel output per year (million tonnes). It's the time-varying piece of the Bartik instrument. It's one global series with no country, so every project gets the same values.

## What went wrong last time

1. **The `.ffill()` bug.** `larger_df.join(wide_steel_df).ffill()` filled **every** null in the regression file with the row above it. 2,505 projects got another project's PID date, plus iso3 codes and amounts. That's why attempt0 exists. *(checked: chat 10/23 and November null review)*
2. **Pivoted wide, then joined to row 0 only.** The steel row landed on the first project and needed a fill to reach the rest. A cross join broadcasts it to every row with no fill at all. *Now `steel_wide_for_export()` does this, and the pipeline tests it on a toy frame with a null.*
3. **Strings, not numbers.** The API sends `"66.4"` as text. Nothing checked the unit either. *Now the pipeline checks the unit is "Million Tonnes" and the values fall in a sane range.*
4. **Source labelling.** The memo says World Steel Association. The API is chinadata.live, which says it republishes worldsteel. *(The API metadata says so; I haven't compared values with a worldsteel yearbook.)*

## Open decisions
- Does R still need `china_steel{year}` wide columns? (`steel_raw <- read_excel(FILE_PATH)`: R reads steel from the main file.) If yes, the export builds them with the broadcast. If R can read a long `(year, steel)` sheet, that's simpler.

## Run
- Pipeline: `py workbench/china_steel/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/china_steel/answer_key/grade.py`
