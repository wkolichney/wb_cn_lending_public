# Step 4: how each regression5 control could be built

Every control is merged onto a project by `(iso3, approval_year)`. "Old script" means the source
is confirmed in `wb_cn_lending_old/attempt0/november_check/attempt1/sql_insert_scripts/` or
`sql_export/main_regression_export.py`. WDI/WGI definitions are the World Bank's standard ones.

## World Bank WDI (API, `wbgapi`; old script `insert_wb_indicator.py`)

| column | how it could be built |
|---|---|
| `NE.TRD.GNFS.ZS` trade % GDP | Pull WDI series NE.TRD.GNFS.ZS for country-year: (exports + imports of goods and services) / GDP × 100, all in current US$. To build it by hand, take NE.EXP.GNFS.CD + NE.IMP.GNFS.CD and divide by NY.GDP.MKTP.CD. |
| `NY.GDP.MKTP.KD` GDP | WDI GDP in constant 2015 US$, pulled for each country-year. It is the base for the log-GDP control and the denominator of `china_export_pct_gdp`. |
| `NY.GDP.MKTP.KD.ZG` GDP growth | WDI annual % change of GDP in constant prices. It can also be computed as the year-on-year % change in `NY.GDP.MKTP.KD`, which is a cross-check of the pull. |
| `NY.GDP.PCAP.KD` GDP per capita | WDI GDP per capita in constant 2015 US$. Equivalent to `NY.GDP.MKTP.KD / SP.POP.TOTL`, so it is a check on two other columns. |
| `SP.POP.TOTL` population | WDI midyear total population. Pull it directly; it is mostly a denominator and rarely null. |
| `NY.GDP.TOTL.RT.ZS` natural-resource rents % GDP | WDI sum of oil, gas, coal, mineral and forest rents as a share of GDP. Pull it directly; it overlaps with the oil/gas columns and could replace them after 2014. |
| `BX.KLT.DINV.WD.GD.ZS` FDI inflow % GDP | WDI net FDI inflows (BoP, current US$) / GDP × 100. Pull it directly. It is total FDI from all sources, unlike `china_fdi_flow`. |
| `DT.DOD.DECT.GN.ZS` external debt % GNI | WDI external debt stocks / GNI × 100, from the International Debt Statistics database. It only covers low and middle-income reporters, so high-income borrowers come back null by design. |
| `FP.CPI.TOTL.ZG` inflation | WDI annual % change in the consumer price index. Pull it directly; for countries with hyperinflation, consider a log or winsorized version. |

## World Bank WGI (API, `wbgapi` db 3; old script `insert_wgi.py`)

| column | how it could be built |
|---|---|
| `GOV_WGI_GE.EST` government effectiveness | WGI estimate, about -2.5 to +2.5, for each country-year. WGI skips 1999 and 2001, so those years need the neighbouring year or are left null. |
| `GOV_WGI_PV.EST` political stability | WGI political stability / absence of violence estimate, same scale and the same 1999/2001 gaps. Pull it the same way as GE. |

## China exposure

| column | how it could be built |
|---|---|
| `china_exports` | IMF IMTS "Exports of goods, FOB, US$" from each country to Mainland China + Hong Kong + Macao, summed (Taiwan excluded), per old `insert_trade_china.py`. An alternative is UN Comtrade with China as the partner, which covers more countries but needs reporter/partner reconciliation. |
| `gdp_2015usd` | The same series as `NY.GDP.MKTP.KD`, carried in the trade table as the denominator. It can be dropped and replaced with a join to the WDI GDP column. |
| `china_export_pct_gdp` | `china_exports / gdp_2015usd × 100`. Note: this divides current-US$ exports by constant-2015-US$ GDP. Building it with `NY.GDP.MKTP.CD` (current US$) would make the units consistent. |
| `china_fdi_flow` | IMF CDIS inward direct investment *positions* (stocks) from China + HK + Macao, per old `fdi_imf.py`. A true *flow* would be the year-on-year change in the position, or a different source (e.g. AidData/MOFCOM), so the column name and its content should be reconciled. |
| `china_steel2000`–`china_steel2025` | One national China steel production series per year, from chinadata.live (old `insert_china_steel.py`), spread wide and identical on every row. It is the "shift" in the Bartik instrument, so it does not need a country join at all. |

## Politics and diplomacy

| column | how it could be built |
|---|---|
| `agree_chn`, `agree_usa` | UNGA voting agreement scores (Bailey, Strezhnev & Voeten, Dataverse doi:10.7910/DVN/LEJUQZ) for each country with China and with the US, per year. COW codes are mapped to ISO3 through the IdealPointDyads file, as in old `insert_un_voting.py`. |
| `ideal_point_distance_chn`, `..._usa` | The absolute difference between the country's and China's (or the US's) UNGA ideal points, from the same Dataverse release. It is preferred over raw agreement because it adjusts for agenda changes across years. |
| `taiwanrecognition` | A 0/1 flag for whether the country formally recognizes Taiwan (ROC) that year, from ICPSR study 30802 (old `insert_taiwan_approval.py`). That source ends early, so recent years could be updated by hand from the ROC MOFA list of diplomatic allies (about 12 countries). |
| `polity2` | Polity5 combined score (-10 to +10) from p5v2018.xls. **Being replaced** by V-Dem `v2x_polyarchy` (0-1, already in `democracy`), which covers 1,516 more regression5 projects. |
| `v2x_pubcorr` | The V-Dem public-sector corruption index (0-1, higher = more corrupt), from the same V-Dem-CY-Core v16 file as `v2x_polyarchy`. It joins on V-Dem's `country_text_id`, which is already ISO3, so it can go into the `democracy` table as another column. |

## Resources, aid, debt, conflict

| column | how it could be built |
|---|---|
| `oil_prod`, `oil_value`, `gas_prod`, `gas_value` | Ross-Mahdavi Oil and Gas 1932-2014 (old `insert_oil_gas.py`), joined on its ISO3 `id`. It **ends in 2014**, so 2015+ needs a replacement: EIA international production (volumes), times a BP/EI average price for value, or WDI oil and gas rents % GDP (NY.GDP.PETR.RT.ZS, NY.GDP.NGAS.RT.ZS). |
| `dac_oda_received` | OECD DAC2A ODA disbursements (US$) from all donors to the recipient, summed per country-year (old `insert_dac_oda.py`, SDMX API). An alternative is WDI `DT.ODA.ODAT.CD` (net ODA received), which is already in ISO3 and needs no name crosswalk. |
| `dsa` | IMF/WB LIC Debt Sustainability Analysis risk rating (low / moderate / high / in distress) from the IMF debt data portal (old `insert_dsa_credit.py`). It only exists for LIC-DSF countries, so a null means "not assessed", not "low risk". |
| `sp_rating` | S&P sovereign long-term foreign-currency rating, converted to a numeric scale via the `ratings.xlsx` lookup (commercial data, not tracked in git). Unrated countries are null, and that is informative: it could get an "unrated" dummy instead of a fill. |
| `num_conflicts`, `war`, `intrastate_conflict`, `conflict_active` | UCDP/PRIO Armed Conflict v26.1, one row per country per conflict, with `location` split into countries (old `insert_conflict.py`). The counts are: number of conflicts, max(intensity = 2) for war, max(type in 3,4) for intrastate, and num > 0 for active. A missing match is deliberately set to 0, because no row in UCDP means no conflict. |
