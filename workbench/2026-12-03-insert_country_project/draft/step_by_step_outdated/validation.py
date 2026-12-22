import pandas as pd
from step1_clean import proj_df, country_alt_df, country_alt_df_clean
from step2_project_iso import proj_country, proj_iso
from pathlib import Path

###### Validation file stuff ######
REPORT_PATH = Path(__file__).parent / 'validation_report.xlsx'

summary = []  # one row per check
tabs = {}     # sheet name -> failing rows

def log(step, sheet, check, df, mask, tab=True):
    bad = df[mask]
    n_projects = proj_df['countryshortname'].isin(bad['countryshortname']).sum()
    summary.append({'step': step, 'sheet': sheet if tab else '', 'check': check,
                    'n_failing': len(bad), 'n_projects_affected': n_projects})
    if tab:
        tabs[sheet] = bad


######  step1_clean ######
# what's missing?
iso3_null_mask = country_alt_df['iso3'].isna()
iso2_null_mask = country_alt_df['iso2'].isna()
name_null_mask = country_alt_df['countryshortname'].isna()

print(len(country_alt_df[iso3_null_mask])) # 6
print(len(country_alt_df[iso2_null_mask])) # 22
print(len(country_alt_df[name_null_mask])) 

# fixed?
iso3_null_mask = country_alt_df_clean['iso3'].isna()
iso2_null_mask = country_alt_df_clean['iso2'].isna()
name_null_mask = country_alt_df_clean['countryshortname'].isna()

print(len(country_alt_df_clean[iso3_null_mask])) # 6
print(len(country_alt_df_clean[iso2_null_mask])) # 6, nice!
print(len(country_alt_df_clean[name_null_mask])) 


######## step2_clean ########
######## step2_merge ########
## proj_country names not in proj_df (sanity only, summary row, no tab)
mask = ~proj_country['countryshortname'].isin(proj_df['countryshortname'])
log('step2', 's2_country_not_in_proj', 'proj_country name not in proj_df', proj_country, mask, tab=False)

## proj_country names not in country_alt
mask = ~proj_country['countryshortname'].isin(country_alt_df_clean['countryshortname'])
log('step2', 's2_country_not_in_alt', 'proj_country name not in country_alt', proj_country, mask)

## proj_iso names not in proj_country, proj_df, country_alt
mask = ~proj_iso['countryshortname'].isin(proj_country['countryshortname'])
log('step2', 's2_iso_not_in_country', 'proj_iso name not in proj_country', proj_iso, mask)

mask = ~proj_iso['countryshortname'].isin(proj_df['countryshortname'])
log('step2', 's2_iso_not_in_proj', 'proj_iso name not in proj_df', proj_iso, mask, tab=False)

mask = ~proj_iso['countryshortname'].isin(country_alt_df_clean['countryshortname'])
log('step2', 's2_iso_not_in_alt', 'proj_iso name not in country_alt', proj_iso, mask)

## iso3, iso2 not in country_alt
mask = ~proj_iso['iso3'].isin(country_alt_df_clean['iso3'])
log('step2', 's2_iso3_not_in_alt', 'proj_iso iso3 not in country_alt', proj_iso, mask)

mask = ~proj_iso['iso2'].isin(country_alt_df_clean['iso2'])
log('step2', 's2_iso2_not_in_alt', 'proj_iso iso2 not in country_alt', proj_iso, mask)

## missing iso3 / iso2
mask = proj_iso[['iso3', 'iso2']].isna().any(axis=1)
log('step2', 's2_iso_missing', 'proj_iso iso3 or iso2 is NaN', proj_iso, mask)




######## write report ########
with pd.ExcelWriter(REPORT_PATH) as writer:
    pd.DataFrame(summary).to_excel(writer, sheet_name='summary', index=False)
    for sheet, bad in tabs.items():
        bad.to_excel(writer, sheet_name=sheet)  # keep index to trace rows back