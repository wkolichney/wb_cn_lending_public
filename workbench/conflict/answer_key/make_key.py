"""Build answers.json for the conflict worksheet, straight from the raw file."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import MANUAL, REGION_CODES, country_alt, lst, need, num, short, text, write_key  # noqa: E402

RAW = need(MANUAL / "ucdp" / "UcdpPrioConflict_v26_1.csv")
u = pd.read_csv(RAW)
ca = country_alt()
ca = ca[ca["iso3"].notna() & ~ca["iso3"].isin(REGION_CODES)]
names = dict(zip(ca["countryshortname"], ca["iso3"]))

since = u[u["year"].between(2000, 2025)]
ex = since.assign(location=since["location"].str.split(", ")).explode("location")
unmatched_raw = sorted(set(ex["location"]) - set(names))

fix = {"Russia (Soviet Union)": "Russia", "Yemen (North Yemen)": "Yemen",
       "Cambodia (Kampuchea)": "Cambodia", "DR Congo (Zaire)": "Congo, Democratic Republic of"}
ex["iso3"] = ex["location"].replace(fix).map(names)
ok = ex.dropna(subset=["iso3"])
win = ok[ok["year"].between(2000, 2021)]
cy = win.groupby(["iso3", "year"])["intensity_level"].max()

Q = {
    "q01": num(len(u)),
    "q02": num(len(since)),
    "q03": lst(unmatched_raw),
    "q04": short("An unmatched name is dropped by the merge, so that country has no conflict rows. "
                 "The export then reads 'no row' as 'no conflict' and writes 0. Russia 2000-20 and "
                 "Yemen 2008-21 became peace years: wrong values, not nulls, so nothing in the "
                 "regression would show it."),
    "q05": num(len(ok)),
    "q06": num(win["iso3"].nunique()),
    "q07": num(win.loc[win["iso3"] == "RUS", "year"].nunique()),
    "q08": text("yes"),
    "q09": short("UCDP lists only ACTIVE conflicts (25+ battle deaths). A country-year that isn't "
                 "listed had no such conflict, so 0 is the true value, not a guess. That's only "
                 "safe if every borrower's name matched: one silent miss and its war years turn "
                 "into peace years."),
    "q10": num((cy == 2).sum()),
}
write_key(__file__, "conflict", RAW, Q)
