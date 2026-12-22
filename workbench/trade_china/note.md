# trade_china

**What it is:** each borrower's goods trade with China (Mainland + Hong Kong + Macao), in current US$, as reported by the borrower. Source: the IMF IMTS API. The % of GDP is made in the export, not here.

## What went wrong last time

1. **Wrong denominator.** Exports in **current** US$ were divided by GDP in **constant 2015** US$ (`NY.GDP.MKTP.KD`). That mixes price bases, so the ratio drifts with inflation. *(checked in `insert_trade_china.py`)* *Now: store levels only; the export divides by `NY.GDP.MKTP.CD`.*
2. **Half the variable.** The memo asks for bilateral **trade** (exports + imports) % GDP. The old loader only had exports. *Now both are loaded.*
3. **Palestine and Kosovo dropped.** The IMF writes them as `WBG` and `KOS`. *(checked)* *Now recoded to PSE and XKX.*
4. **Inner join with GDP** silently dropped every country-year with trade but no GDP. *Now there's no join in the loader.*
5. **Manual CSV download** with a timestamped name. *Now an API call with a saved snapshot.*

## Open decisions
- **Hong Kong and Macao in or out?** Including them catches trade routed through HK but also counts HK re-exports. Currently in.
- `SCG` (Serbia and Montenegro, 2003-06) recoded to SRB. That's a judgment call.
- China itself appears as a reporter (its trade with HK and Macao). Drop it in the export if China-as-borrower is dropped.
- Optional: fill gaps from China's own reports (mirror data), the same idea as FDI.

## Run
- Pipeline: `py workbench/trade_china/pipeline/main.py`
- Worksheet: `draft/worksheet.ipynb` → `py workbench/trade_china/answer_key/grade.py`
