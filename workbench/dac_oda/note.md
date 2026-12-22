# dac_oda

**What it is:** total ODA disbursed to each borrower per year, from all official donors, in current US$ millions. Source: the OECD DAC2A API. The memo wants it as a % of GDP (made in the export).

## What went wrong last time

1. **The values were about 97% too low.** The bulk request (every donor × every recipient, JSON) came back with roughly one year per donor-recipient series. *(November null review)* Afghanistan 2010 was $151M in the old table. *Now it's $6,072M. (checked)*
2. **Double counting on top of that.** The export summed every "donor", including aggregates like DAC Members, G7 and Official donors. *Now one row per recipient-year: the `ALLD` total, no summing.*
3. **Kosovo dropped.** The DAC code is `XKV`, not `XKX`. *(checked)* *Now recoded.*
4. **"Caribbean" was filed under the CSS region code** through `country_alternate`. *Now regions are dropped.*
5. **The log killed negative values.** Net ODA can be negative (67 country-years here, checked). `log(x+1)` turns those into NaN and R drops the project. *Use `asinh()` in R.*
6. **Exported as a US$ level,** but the memo asks for % of GDP. *Divide by `NY.GDP.MKTP.CD` in the export (current prices on both sides).*

## Open decisions
- **Null = 0?** Yacine said yes (12/4). That's fair for non-eligible countries (the high-income and EU borrowers have no rows at all). It isn't fair for a missing year inside an eligible country's series. Check which kind each null is.
- Current or constant prices: current for the % of GDP (what's loaded). Constant only if you want a level over time.

## Run
- Pipeline: `py workbench/dac_oda/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/dac_oda/answer_key/grade.py`
