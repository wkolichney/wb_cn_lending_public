"""Carry the last non-null value forward within a country, for the regression export.

User decision 2026-12-03: S&P rating and DSA use the previous non-null year instead of a
zero-fill (R today) or a drop. The raw tables stay unfilled; this runs at export time and adds
`<col>_from_year` so every filled value can be traced back to the year it came from.
"""
import pandas as pd


def carry_forward(df, cols, by="iso3", year="year", max_gap=None):
    """df: one row per (by, year). For each col, fill NaN from the latest earlier non-null year
    of the same `by`. max_gap: max years back a value may travel (None = no limit).
    Only fills forward in time, never backward (a 2005 rating is never used for 2003)."""
    out = df.sort_values([by, year]).copy()
    for col in cols:
        src = out[year].where(out[col].notna())
        out[f"{col}_from_year"] = src.groupby(out[by]).ffill()
        filled = out[col].groupby(out[by]).ffill()
        if max_gap is not None:
            too_old = (out[year] - out[f"{col}_from_year"]) > max_gap
            filled = filled.mask(too_old)
            out[f"{col}_from_year"] = out[f"{col}_from_year"].mask(too_old)
        out[col] = filled
    return out


if __name__ == "__main__":  # self-test on toy data
    t = pd.DataFrame({"iso3": ["AAA"] * 5 + ["BBB"] * 3,
                      "year": [2000, 2001, 2002, 2003, 2004, 2000, 2001, 2002],
                      "dsa": [None, "Low", None, None, "High", "Moderate", None, None]})
    r = carry_forward(t, ["dsa"])
    assert r["dsa"].fillna("-").tolist() == ["-", "Low", "Low", "Low", "High", "Moderate", "Moderate", "Moderate"], r
    assert r["dsa_from_year"].fillna(0).tolist() == [0, 2001, 2001, 2001, 2004, 2000, 2000, 2000], r
    r2 = carry_forward(t, ["dsa"], max_gap=1)
    assert r2.loc[(r2.iso3 == "AAA") & (r2.year == 2003), "dsa"].isna().all()
    assert r2.loc[(r2.iso3 == "BBB") & (r2.year == 2001), "dsa"].eq("Moderate").all()
    print("carry_forward self-test ok")
    print(r.to_string(index=False))
