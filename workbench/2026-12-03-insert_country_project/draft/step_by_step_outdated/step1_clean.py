import pandas as pd
from step0a_import_country_alt import country_alt_import
from step0b_import_wb_proj import proj_import

country_alt_df = country_alt_import.copy()
proj_df = proj_import.copy()


# incase "NA" gets read in as a null value, even tho it shouldn't
country_alt_df_clean = country_alt_df.loc[country_alt_df['iso3'] == 'NAM', 'iso2'] = 'NA'

# easy way to fill nulls in iso2, since i did focus more on iso3 and the country name than iso2
## however, there shouldn't really be any instances of this
country_alt_df_clean['iso2'] = country_alt_df_clean['iso2'].fillna(country_alt_df_clean.groupby('iso3')['iso2'].transform('first'))

