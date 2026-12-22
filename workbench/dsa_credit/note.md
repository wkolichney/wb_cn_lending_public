# dsa_credit

**What it is:** two different country-year risk measures in one table.
- **DSA:** the IMF/World Bank debt-distress risk (Low / Moderate / High / In debt distress). Public, but only for low-income (LIC-DSF) countries, from 2007.
- **Credit rating:** a sovereign rating on a 1 (AAA) to 22 (D) scale. **Commercial data (EIU, through Tianyi): never commit it, never share it.** Covers 2005-2023, only countries that get rated.

## What went wrong last time

1. **A left merge from DSA threw away ratings.** Every rated country without a DSA (Nigeria, Jamaica…) lost its rating. *(chat 10/27)* *Now an outer merge: 895 DSA-only and 1,827 rating-only rows kept. (checked)*
2. **R zero-filled both.** A missing DSA became "Low risk" and a missing rating became 0, i.e. "worse than D". Both invent information. *(November null review)*
3. **The ffill/bfill attempt** recovered little, because many countries are never rated, and it used future values for past years. *(chat 12/4)*
4. **The question "is a credit rating the same thing as DSA?"** (variables memo). It isn't; they cover almost opposite sets of countries. *The worksheet asks you to explain this.*
5. **The ratings file changed shape.** It used to have `rating` and `lookup` sheets. Now it's one sheet (`Hoja1`) with the lookup in columns H-K. *(checked)* *The pipeline checks the lookup header and the 1..22 ids.*

## Checked, safe
- The ratings file is dyadic (origin × destination). The rating is the same for every origin in all 2,552 destination-years, so collapsing to one row per country-year loses nothing.

## Open decisions (coauthors)
- **Unrated / no DSA:** NA (rows drop), or a "not rated" category (keeps rows, +~470 projects per the 12/4 estimate)? Not 0, and not "Low".
- Which agency's letters go in the codebook (S&P was used last time; the 1-22 id is what R uses).

## Run
- Pipeline: `py workbench/dsa_credit/pipeline/main.py` (`_out/` is gitignored)
- Worksheet: `draft/worksheet.ipynb` → `py workbench/dsa_credit/answer_key/grade.py`
