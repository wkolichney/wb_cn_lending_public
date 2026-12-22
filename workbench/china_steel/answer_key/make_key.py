"""Build answers.json for the china_steel worksheet, straight from the raw snapshot."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import API_CACHE, need, num, short, text, write_key  # noqa: E402

RAW = need(API_CACHE / "china_steel_raw.json")
body = json.loads(RAW.read_text(encoding="utf-8"))
df = pd.DataFrame(body["data"]["data"])
df["year"] = df["date"].astype(int)
df["china"] = df["china"].astype(float)

Q = {
    "q01": num(len(df)),
    "q02": num(df["year"].min()),
    "q03": num(df["year"].max()),
    "q04": text(["million tonnes", "million metric tons", "million tons", "mt", "million tonnes (mt)"]),
    "q05": text(["str", "string", "object", "text"]),
    "q06": num(df.loc[df["year"] == 2015, "china"].iloc[0], tol=0.05),
    "q07": num(len(df[df["year"] >= 2000])),
    "q08": num(1),
    "q09": short("larger_df.join(wide_steel_df).ffill() forward-filled EVERY column of the joined "
                 "frame, so any null (PID date, iso3, amounts, controls) took the value of the row "
                 "above it, another project's value. The fix only ffills the steel columns. "
                 "Better: never ffill; broadcast the one steel row with a cross join."),
    "q10": short("Steel has no country dimension. Keep it long (year, value) in the DB and let the "
                 "export/R attach the lag it needs (R builds ln_steel_lag = log(steel at year-1)). "
                 "If R still wants china_steel{year} columns, build them as a broadcast, no ffill."),
}
write_key(__file__, "china_steel", RAW, Q)
