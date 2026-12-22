"""Build answers.json for the trade_china worksheet, straight from the raw snapshots."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import API_CACHE, country_set, lst, need, num, short, text, write_key  # noqa: E402

RAW = need(API_CACHE / "trade_china_raw.csv")
WB = need(API_CACHE / "wb_indicator_raw.csv")
raw = pd.read_csv(RAW, low_memory=False)
C = country_set()

since = raw[raw["TIME_PERIOD"].between(2000, 2025)]
codes = set(since["COUNTRY"])
non_iso_borrowers = sorted({"KOS", "WBG", "SCG"} & codes)   # IMF codes standing in for XKX, PSE, SRB

since = since.assign(iso3=since["COUNTRY"].replace({"KOS": "XKX", "WBG": "PSE", "SCG": "SRB"}))
tot = since.groupby(["iso3", "TIME_PERIOD", "INDICATOR"])["OBS_VALUE"].sum(min_count=1).unstack()
tot = tot[tot.index.get_level_values("iso3").isin(C)].dropna(how="all")

nga = tot.loc[("NGA", 2019)]
wb = pd.read_csv(WB, keep_default_na=False, na_values=[""])
gdp = wb[(wb["iso3"] == "NGA") & (wb["year"] == 2019) & (wb["indicator_code"] == "NY.GDP.MKTP.CD")]["value"].iloc[0]

Q = {
    "q01": num(len(raw)),
    "q02": text(["us dollars", "usd", "us$", "dollars", "u.s. dollars"]),
    "q03": lst(non_iso_borrowers),
    "q04": num(len(tot)),
    "q05": num(round(nga["XG_FOB_USD"] / 1e6), tol=1),
    "q06": num((tot["XG_FOB_USD"].isna() & tot["MG_CIF_USD"].notna()).sum()),
    "q07": num(round((nga["XG_FOB_USD"] + nga["MG_CIF_USD"]) / gdp * 100, 2), tol=0.05),
    "q08": short("Exports are current US$. NY.GDP.MKTP.KD is constant 2015 US$. Dividing one by "
                 "the other mixes price bases, so the ratio drifts with inflation (the old "
                 "trade_china did exactly this). Use NY.GDP.MKTP.CD."),
    "q09": short("Decision. HK and Macao are Chinese territory and a lot of China trade is routed "
                 "through HK, so leaving them out undercounts. But HK also re-exports other "
                 "countries' goods, so including it overcounts. Pick one, say why in the codebook, "
                 "and maybe run Mainland-only as a robustness check."),
    "q10": short("The memo asks for bilateral trade (exports + imports) % GDP. The old loader only "
                 "had exports."),
}
write_key(__file__, "trade_china", RAW, Q)
