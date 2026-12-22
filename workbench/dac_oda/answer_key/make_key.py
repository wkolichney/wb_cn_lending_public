"""Build answers.json for the dac_oda worksheet, straight from the raw snapshot."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import API_CACHE, country_set, lst, need, num, short, text, write_key  # noqa: E402

RAW = need(API_CACHE / "dac_oda_raw.csv")
raw = pd.read_csv(RAW, low_memory=False)
C = country_set()

iso = raw["RECIPIENT"].replace({"XKV": "XKX"})
kept = raw[iso.isin(C) & raw["TIME_PERIOD"].between(2000, 2025)].assign(iso3=iso)
afg = kept[(kept["iso3"] == "AFG") & (kept["TIME_PERIOD"] == 2010)]["OBS_VALUE"].iloc[0]

Q = {
    "q01": num(len(raw)),
    "q02": num(raw["DONOR"].nunique()),
    "q03": text(["millions", "million", "6", "us$ millions", "usd millions", "millions of us dollars"]),
    "q04": short("V = current prices (that year's dollars). Q = constant prices (base year 2024 "
                 "dollars, inflation removed). For a share of GDP use current prices over current-"
                 "US$ GDP; for a level over time, constant is better."),
    "q05": lst(["XKV"]),
    "q06": num(len(kept)),
    "q07": num(round(afg), tol=1),
    "q08": num((kept["OBS_VALUE"] < 0).sum()),
    "q09": short("Net ODA can be negative (repayments larger than new disbursements). log(x+1) is "
                 "undefined for x <= -1, so those rows became NaN and dropped. asinh(x) behaves "
                 "like log for big x and is defined for negatives and zero."),
    "q10": short("Null = 0 is fair when the country gets no ODA because it isn't ODA-eligible "
                 "(rich or graduated). Most borrowers with no row here are high income; Russia, "
                 "Romania, Bulgaria and Poland are likely ex-'Part II' countries whose aid was "
                 "counted as 'official aid', not ODA (a guess: check the DAC list history). "
                 "It's NOT fair when the value is missing because the pull broke (the old bulk "
                 "request). Check which one it is before filling."),
    "q11": short("The old bulk request (all donors x all recipients, JSON) came back with about "
                 "one year per donor-recipient series, and the export then summed those scraps "
                 "plus aggregate donors (DAC members, G7, official donors). Values were ~97% too "
                 "low (AFG 2010 = $151M). Fix: ask for the ALLD total directly, no summing."),
}
write_key(__file__, "dac_oda", RAW, Q)
