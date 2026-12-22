# SHOULD DO AFTER JOIN/UNIQUE, not at the country_alternate level


import requests
import pandas as pd
from step1_clean import country_alt_df_clean

df = country_alt_df_clean.copy()

# 1. Pull every country and aggregate from the Indicators API (about 300 entries, one page)
r = requests.get("https://api.worldbank.org/v2/country",
                 params={"format": "json", "per_page": 500})
wb = r.json()[1]

# 2. Build the lookup: iso3 -> True if it's an aggregate
is_agg = {c["id"]: c["region"]["value"].strip() == "Aggregates" for c in wb}

# 3. Map it onto your data
df["is_region"] = df["iso3"].map(is_agg)

# 4. Rows with no iso3 can't be looked up, so treat them as regions,
#    except for former countries
former_countries = {"Czechoslovakia"}
no_code = df["iso3"].isna() | (df["iso3"].astype(str).str.strip() == "")
df.loc[no_code, "is_region"] = ~df.loc[no_code, "countryshortname"].isin(former_countries)

df["is_region"] = df["is_region"].astype(bool)

# 5. Show any iso3 code the API didn't recognize, so it isn't silently marked False
unknown = df[~no_code & ~df["iso3"].isin(is_agg.keys())]
if not unknown.empty:
    print("Not found in WB API:\n", unknown)