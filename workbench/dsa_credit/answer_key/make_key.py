"""Build answers.json for the dsa_credit worksheet, straight from the raw files.
answers.json is gitignored: the ratings file is commercial. Only counts go in here."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import MANUAL, country_alt, country_set, lst, need, num, short, text, write_key  # noqa: E402

DSA = need(MANUAL / "debt_data_portal_datasets.xls")
RAT = need(MANUAL / "ratings.xlsx")
dsa = pd.read_excel(DSA, sheet_name="IMF risk analysis of countries")
rat = pd.read_excel(RAT, sheet_name="Hoja1", usecols=["iso3_d", "year", "rating"])
C = country_set()
ca = country_alt()
names = dict(zip(ca["countryshortname"], ca["iso3"]))

years = [c for c in dsa.columns if str(c).isdigit()]
long = dsa.melt(id_vars="Country", value_vars=years, var_name="year", value_name="dsa").dropna(subset=["dsa"])
long["year"] = long["year"].astype(int)
long["iso3"] = long["Country"].map(names)
unmatched = sorted(set(long.loc[long["iso3"].isna() | ~long["iso3"].isin(C), "Country"]))
d = long[long["iso3"].isin(C)][["iso3", "year", "dsa"]]

r = rat.dropna(subset=["rating"])
per = r.groupby(["iso3_d", "year"])["rating"].nunique()
r1 = r.drop_duplicates(["iso3_d", "year"]).rename(columns={"iso3_d": "iso3"})

m = d.merge(r1, on=["iso3", "year"], how="outer")
m = m[m["iso3"].isin(C) & m["year"].between(2000, 2025)]

Q = {
    "q01": num(len(dsa)),
    "q02": num(int(min(int(y) for y in years))),
    "q03": lst(sorted(long["dsa"].unique())),
    "q04": lst(unmatched),
    "q05": num(len(rat)),
    "q06": num(len(per)),
    "q07": text("yes" if (per == 1).all() else "no"),
    "q08": num(len(m)),
    "q09": num((m["dsa"].notna() & m["rating"].isna()).sum()),
    "q10": num((m["dsa"].isna() & m["rating"].notna()).sum()),
    "q11": short("Leave it NA, or add a 'not rated' category, and let the coauthors choose. Zero "
                 "(or the bottom code) says 'worse than D', and 'Low' says 'safe': both invent "
                 "information. Ffill/bfill doesn't help much either: many countries are never "
                 "rated, and filling backwards uses the future."),
    "q12": short("Different things. DSA = IMF/World Bank judgment of debt-distress risk, made "
                 "only for low-income (LIC-DSF) countries. Credit rating = private agency's view "
                 "of default risk for countries that ask to be rated (mostly market access). "
                 "They cover nearly opposite sets of countries, so a left merge from either side "
                 "throws the other away."),
}
write_key(__file__, "dsa_credit", f"{DSA} + {RAT}", Q)
