# wb_indicator

**What it is:** World Bank API values per country-year: GDP, growth, population, inflation, trade % GDP, FDI inflows % GDP, external debt % GNI, resource rents (oil, gas, total), plus the two WGI governance scores. One API, one loader.

## What went wrong last time

1. **No 2001 for WGI.** WGI was published every two years before 2002, so every 2001 project dropped. *(checked: 0 countries have a 2001 value)*
2. **Trade % GDP is blank for whole countries.** WDI has nothing for 14 borrowers, including Nigeria, Jamaica, Liberia and Burundi. The export rebuilt it from BoP exports and imports, but R line 418 overwrote the fix with the raw WDI column. *(checked)*
3. **External debt % GNI only covers Debtor Reporting System countries.** 57 countries in our list have no value. Those are upper-middle and high income, so the gap isn't random. *(checked count; the "not random" part comes from the November null review)*
4. **Oil/gas came from a dataset that ends in 2014,** and R zero-filled it, so 2015+ oil producers read as non-producers. *Now replaced by WDI oil and gas rents.*
5. **Region codes counted as countries.** AFE, AFW, EAS, WLD etc. sit in `country_alternate` and match the API's regional aggregates. *Now dropped (`NOT_A_COUNTRY`).*
6. **Two libraries, two loaders** (bblocks for WDI, wbgapi for WGI). *Now one plain `requests` call per indicator.*

## Open decisions (yours or the coauthors')
- 2001 WGI: impute the mean of 2000 and 2002 in the export, or accept the loss?
- Argentina CPI is missing for 2000-2017. Use `NY.GDP.DEFL.KD.ZG` (GDP deflator, now pulled) as a fallback?
- External debt gaps: find a second source (QEDS) or drop the control?

## Run
- Pipeline: `py workbench/wb_indicator/pipeline/main.py` (`DRY_RUN = True` in config writes `_out/` and touches no DB)
- Worksheet: `draft/worksheet.ipynb` → `py workbench/wb_indicator/answer_key/grade.py`
