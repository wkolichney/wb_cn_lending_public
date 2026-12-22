"""Build answers.json for the vdem worksheet, straight from the raw file."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import MANUAL, country_set, lst, need, num, short, text, write_key  # noqa: E402

RAW = need(MANUAL / "V-Dem-CY-Core-v16_csv" / "V-Dem-CY-Core-v16.csv")
cols = ["country_text_id", "year", "v2x_polyarchy", "v2x_libdem", "v2x_pubcorr"]
v = pd.read_csv(RAW, usecols=cols)
C = country_set()

since = v[v["year"] >= 2000]
win = since[since["year"] <= 2025]
kept = win[win["country_text_id"].isin(C)]
srb = kept[(kept["country_text_id"] == "SRB") & (kept["year"] == 2003)]["v2x_polyarchy"].iloc[0]

Q = {
    "q01": num(len(v)),
    "q02": num(v["year"].min()),
    "q03": num(v["year"].max()),
    "q04": lst(sorted(set(since["country_text_id"]) - C)),
    "q05": num(len(kept)),
    "q06": num(kept["v2x_pubcorr"].isna().sum()),
    "q07": lst(sorted(C - set(kept["country_text_id"]))),
    "q08": num(round(srb, 3), tol=0.001),
    "q09": text("yes"),
    "q10": short("Polity5 (polity2) stops in 2018, so every 2019-2021 project lost its democracy "
                 "score and dropped. V-Dem runs to 2025. Polity also skips countries under 500k "
                 "people and codes Bosnia -66 (no score)."),
    "q11": short("Coauthor call. v2x_polyarchy = electoral democracy (free elections); "
                 "v2x_libdem = polyarchy plus rule of law and checks on the executive. The memo "
                 "names libdem; the November fix used polyarchy. Load both, let the model pick, "
                 "and write the choice in the handoff note."),
}
write_key(__file__, "vdem", RAW, Q)
