"""Build answers.json for the un_voting worksheet, straight from the raw files."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import MANUAL, country_set, lst, need, num, short, text, write_key  # noqa: E402

AGREE = need(MANUAL / "un_voting" / "AgreementScores.csv")
DYADS = need(MANUAL / "un_voting" / "IdealPointDyads1946-2025.csv")
a = pd.read_csv(AGREE, usecols=["ccode1", "ccode2", "year", "agree", "IdealPointDistance"])
d = pd.read_csv(DYADS, usecols=["ccode1", "iso3c1", "ccode2", "iso3c2"])
C = country_set()

cn_us = a[a["ccode2"].isin([2, 710]) & a["year"].between(2000, 2025)]
m = {**dict(zip(d["ccode1"], d["iso3c1"])), **dict(zip(d["ccode2"], d["iso3c2"]))}
unmapped = sorted(set(cn_us["ccode1"]) - set(d["ccode1"]))  # ccode1 side only, like the old code
m[990] = "WSM"
iso = cn_us["ccode1"].map(m).replace({"YUG": "SRB"})
kept = cn_us[iso.isin(C)].assign(iso3=iso[iso.isin(C)])
samoa = kept[(kept["iso3"] == "WSM") & (kept["year"] == 2010) & (kept["ccode2"] == 710)]["agree"].iloc[0]
yug_years = sorted(d.loc[d["iso3c1"] == "YUG", "ccode1"].unique())

Q = {
    "q01": num(len(a)),
    "q02": num(len(cn_us)),
    "q03": lst(unmapped),
    "q04": text("yug"),
    "q05": num(((cn_us["agree"].notna()) & (cn_us["IdealPointDistance"].isna())).sum()),
    "q06": num(len(kept)),
    "q07": lst(sorted(C - set(kept["iso3"]))),
    "q08": num(round(samoa, 3), tol=0.001),
    "q09": short("Distance between the two countries' estimated ideal points (one-dimension "
                 "position from all UNGA roll calls; higher = closer to the US/West). Bigger "
                 "distance = less aligned. 'agree' is the raw share of matching votes; distance "
                 "corrects for which votes were on the agenda that year."),
    "q10": short("China vs itself has no dyad, so Chinese projects (224 in the old window) have no "
                 "value. That's correct, not a bug: either drop China-as-borrower from the sample "
                 "or set alignment to a fixed value on purpose. Coauthor call."),
    "q11": short("cn_df.dropna() dropped a row when ANY column was null. Tajikistan 2001 has an "
                 "agree score but no distance, so it vanished. Drop on the columns you need, "
                 "or keep the row with a null."),
}
write_key(__file__, "un_voting", AGREE, Q)
