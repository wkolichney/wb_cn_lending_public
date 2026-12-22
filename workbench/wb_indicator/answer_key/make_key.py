"""Build answers.json for the wb_indicator worksheet, straight from the raw snapshot."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import API_CACHE, REGION_CODES, country_set, lst, need, num, short, text, write_key  # noqa: E402

RAW = need(API_CACHE / "wb_indicator_raw.csv")
raw = pd.read_csv(RAW, keep_default_na=False, na_values=[""])
C = country_set()

clean = raw[raw["iso3"].isin(C) & raw["year"].between(2000, 2025) & raw["value"].notna()]
win = clean[clean["year"].between(2000, 2021)]


def never(code):
    return C - set(win.loc[win["indicator_code"] == code, "iso3"])


no_trade = never("NE.TRD.GNFS.ZS")
w = win.pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index()
bop = w.dropna(subset=["BX.GSR.GNFS.CD", "BM.GSR.GNFS.CD", "NY.GDP.MKTP.CD"])
rebuildable = set(bop["iso3"]) & no_trade

nga = clean[(clean["iso3"] == "NGA") & (clean["year"] == 2015)
            & (clean["indicator_code"] == "NY.GDP.PETR.RT.ZS")]["value"].iloc[0]
wgi_2001 = clean[(clean["indicator_code"] == "GOV_WGI_GE.EST") & (clean["year"] == 2001)]["iso3"].nunique()

Q = {
    "q01": num(len(raw)),
    "q02": num(raw["indicator_code"].nunique()),
    "q03": lst(REGION_CODES),
    "q04": short("They are World Bank regions, not countries. The API returns a regional aggregate "
                 "for each one, so a regional project would get, e.g., all of Western and Central "
                 "Africa's GDP as if it were one country's. Drop them before the export."),
    "q05": num(len(clean)),
    "q06": num(len(no_trade)),
    "q07": lst(no_trade),
    "q08": num(len(rebuildable)),
    "q09": num(wgi_2001),
    "q10": short("WGI was published every two years before 2002, so 2001 has no value and every "
                 "2001 project drops. Fill it in the export (mean of 2000 and 2002) and flag it "
                 "as imputed. Keep the loader raw."),
    "q11": num(round(nga, 2), tol=0.01),
    "q12": num(len(never("DT.DOD.DECT.GN.ZS"))),
    "q13": short("External debt (IDS) only covers countries that report to the World Bank Debtor "
                 "Reporting System, mostly low and middle income. Upper-middle and high income "
                 "borrowers (Romania, Chile, Poland...) are missing, so it's not missing at random: "
                 "dropping them tilts the sample toward poorer, more indebted borrowers."),
    "q14": text("yes"),
    "q15": short("NY.GDP.MKTP.CD (current US$). Trade with China and ODA are current US$, so "
                 "dividing by constant-2015 GDP (NY.GDP.MKTP.KD, what trade_china used last time) "
                 "mixes price bases and drifts with inflation."),
}
write_key(__file__, "wb_indicator", RAW, Q)
