# china_fdi

**What it is:** the stock of Chinese direct investment (Mainland + Hong Kong + Macao) held in each borrower, per year, in US$. Source: the IMF Direct Investment Positions API (DIP, the successor of CDIS). It starts in 2009.

## What went wrong last time

1. **Called it a flow; it's a stock.** The column was `china_fdi_flow`, but "Direct Investment Positions" is a stock (how much is invested in total), not a flow (how much arrived that year). *(checked: the indicator is a position)* *Now `fdi_stock_usd`.*
2. **Only one side of the story.** Only what the host country reported (`O`) was loaded. China also reports what it holds in each country (`SCC`, "derived from the counterpart"). Using China's side where the host is silent takes 1,618 country-years to 3,016. *(checked)* *Now: host-reported if present, else China's side, flagged in `fdi_source`.*
3. **R zero-filled it.** Every pre-2009 year and every unreported year became 0, and the log controls ended up a constant 0. FDI never actually reached a model. *(November null review)*
4. **Memo drift.** The memo says UNCTAD (Africa only), then "change to IMF CDIS". Also, WDI `BX.KLT.DINV.WD.GD.ZS` (in `wb_indicator`) is **all** FDI inflows % GDP, which is a different variable. Don't mix the two up in the write-up.

## Still true
- **2000-2008 has no IMF data at all.** Leave it NA. Don't zero-fill it.
- **Confidential cells** (`STATUS = C`, 4,647 of them) have no value. That means hidden, not zero and not "not reported".
- **Can China's side stand in for the host's? Only partly.** The pipeline's step 2b compares them wherever both report (`_out/fdi_perspective_summary.csv`, run 12/19/2026, borrowers 2009-2025):
  - 840 pairs where both are positive. Median SCC/O = 1.02, so China's side **isn't biased up or down on average**.
  - It's **noisy cell by cell**: only 16% of pairs are within ±25% and 27% within ±50%. Log correlation is 0.80.
  - Hong Kong pairs run low (median 0.73). Macao is almost all zeros.
  - **The weak spot:** 71% of the cells we fill with China's side belong to "sparse" reporters (hosts with an O value in under half their cells). There are only 19 overlap pairs for those hosts (median 0.20), too few to trust.
  - So China's reports are fine for "roughly how much Chinese FDI is there" but not as a precise substitute. Keep `fdi_source` in the export, so the model can add a dummy or run a reported-only robustness check.
- Example of a big gap: Nigeria 2024 is $0.5bn by its own report and $2.7bn by China's.
- China as host is excluded (that would be HK/Macao money flowing into China).

## Open decisions
- HK in or out (HK is a big conduit for Chinese FDI)?
- 2000-2008: another source (MOFCOM from 2003, UNCTAD 2001-2012), or FDI models on 2009+ only?

## Run
- Pipeline: `py workbench/china_fdi/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/china_fdi/answer_key/grade.py`
