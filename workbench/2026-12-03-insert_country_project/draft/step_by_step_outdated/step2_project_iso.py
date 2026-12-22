import pandas as pd
from step1_clean import proj_df, country_alt_df_clean

proj_country = proj_df.drop_duplicates(subset = 'countryshortname')
proj_country = proj_country[['countryshortname']]

proj_iso = proj_country.merge(country_alt_df_clean)