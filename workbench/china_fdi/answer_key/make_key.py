"""Build answers.json for the china_fdi worksheet, straight from the raw snapshot."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_worksheet"))
from keylib import API_CACHE, country_set, cp, need, num, short, text, write_checkpoints, write_key  # noqa: E402

RAW = need(API_CACHE / "china_fdi_raw.csv")
raw = pd.read_csv(RAW, low_memory=False)
C = country_set() - {"CHN"}

v = raw[raw["OBS_VALUE"].notna()].copy()
v["iso3"] = v["COUNTRY"].replace({"KOS": "XKX", "WBG": "PSE"})
v = v[v["iso3"].isin(C)]

reported_only = v[v["DV_TYPE"] == "O"].groupby(["iso3", "TIME_PERIOD"]).size()
o = v[v["DV_TYPE"] == "O"].set_index(["COUNTRY", "COUNTERPART_COUNTRY", "TIME_PERIOD"])["OBS_VALUE"]
s = v[v["DV_TYPE"] == "SCC"].set_index(["COUNTRY", "COUNTERPART_COUNTRY", "TIME_PERIOD"])["OBS_VALUE"]
best = o.combine_first(s).reset_index()
best["iso3"] = best["COUNTRY"].replace({"KOS": "XKX", "WBG": "PSE"})
total = best.groupby(["iso3", "TIME_PERIOD"])["OBS_VALUE"].sum(min_count=1).dropna()
nga = total.loc[("NGA", 2015)]

parts = best.groupby(["iso3", "TIME_PERIOD"])["COUNTERPART_COUNTRY"].agg(frozenset)
mainland_years = int(parts.map(lambda p: "CHN" in p).sum())
macao_only = parts[parts == frozenset({"MAC"})]
macao_only_zero = int((total.loc[macao_only.index] == 0).sum())

both = pd.concat([o.rename("o"), s.rename("s")], axis=1, join="inner")
both = both[(both["o"] > 0) & (both["s"] > 0)]

Q = {
    "q01": num(len(raw)),
    "q02": num(raw["STATUS"].eq("C").sum()),
    "q03": short("O = the host country reported what it received from China. SCC = derived from "
                 "the counterpart: China's own report of what it holds in that country (mirror "
                 "data). Same quantity, two reporters; they often disagree."),
    "q04": num(len(reported_only)),
    "q05": num(len(total)),
    "q06": text(["stock", "position", "a stock", "stock (position)"]),
    "q07": num(int(raw["TIME_PERIOD"].min())),
    "q08": num(round(nga / 1e6), tol=1),
    "q09": num(round(float((both["s"] / both["o"]).median()), 2), tol=0.05),
    "q10": short("No IMF source covers 2000-2008. Options: leave NA and restrict FDI models to "
                 "2009+; use another source for the early years (China MOFCOM outward FDI "
                 "bulletin from 2003, UNCTAD bilateral 2001-2012); or drop the control. Do NOT "
                 "zero-fill: R did that last time and the variable was a constant 0."),
    "q11": short("Mostly no. The old loader took only reported (O) values, about 54% coverage; "
                 "adding China-side derived values (SCC) takes it to about 95% for 2009-2021 "
                 "(November review). That's the 'other partner perspective'."),
    "q12": num(mainland_years),
    "q13": num(len(macao_only)),
    "q14": short(f"Almost all of them are 0 ({macao_only_zero} of {len(macao_only)}): Macao reports "
                 "no investment there, while Mainland and HK are missing (hidden or not reported). "
                 "So the 'China total' of 0 says nothing about Mainland or HK money. Treat it as "
                 "unknown: set it to NA, or at least filter on fdi_chn_hkg_mac_missing. Don't read "
                 "it as zero Chinese FDI. (In all of them Mainland and HK are confidential, STATUS C. "
                 "Decided 12/20/2026: the pipeline sets the combined total to NA there.)"),
}
write_key(__file__, "china_fdi", RAW, Q)

# Checkpoints: one per worksheet step, so a wrong turn shows up at the step that caused it.
valued = raw[raw["OBS_VALUE"].notna()]
recoded = valued.assign(iso3=valued["COUNTRY"].replace({"KOS": "XKX", "WBG": "PSE"}))
best_cy = best.groupby(["iso3", "TIME_PERIOD"]).ngroups
CP = {
    # Step 1: raw
    "raw_rows": cp(len(raw), "read RAW with no filters"),
    "raw_conf": cp(int(raw["STATUS"].eq("C").sum()), "STATUS == 'C'"),
    "raw_null_value": cp(int(raw["OBS_VALUE"].isna().sum()),
                         "OBS_VALUE.isna(): should equal raw_conf (every hidden cell is empty, nothing else is)"),
    # Step 2: keep rows with a value
    "valued_rows": cp(len(valued), "raw minus null OBS_VALUE = raw_rows - raw_null_value"),
    # Step 3: borrowers only
    "borrower_rows": cp(len(v), "recode KOS->XKX and WBG->PSE FIRST, then keep iso3 in BORROWERS (CHN is already out). "
                               "Too high = non-borrowers kept (HKG, MAC, rich countries, regions)."),
    "borrower_hosts": cp(int(v["iso3"].nunique()), "v['iso3'].nunique()"),
    "lost_to_recode_if_skipped": cp(int(recoded["iso3"].isin(["XKX", "PSE"]).sum()),
                                    "rows that only survive because of the recode: iso3 in XKX/PSE after recoding"),
    # Step 4: O only (the old way)
    "o_rows": cp(len(o), "DV_TYPE == 'O' within v"),
    "scc_rows": cp(len(s), "DV_TYPE == 'SCC' within v"),
    "o_country_years": cp(len(reported_only), "distinct (iso3, TIME_PERIOD) among O rows"),
    # Step 5: O else SCC, per host x counterpart x year
    "best_rows_predict": cp(len(best), "predict BEFORE combining: o_rows + (SCC rows whose key has no O row)"),
    "best_rows": cp(len(best), "one row per (COUNTRY, COUNTERPART_COUNTRY, TIME_PERIOD); O wins where both exist"),
    "best_from_scc": cp(len(best) - len(o), "best_rows - o_rows: cells only China's side fills"),
    # Step 6: sum to country-year
    "country_years_predict": cp(best_cy, "predict BEFORE the groupby: distinct (iso3, TIME_PERIOD) in best. "
                                         "A groupby makes one row per group; nulls don't change that."),
    "country_years": cp(len(total), "groupby (iso3, TIME_PERIOD), sum(min_count=1). If 4352: you skipped the borrower filter"),
    "first_year": cp(int(best["TIME_PERIOD"].min()), "min TIME_PERIOD"),
    "last_year": cp(int(best["TIME_PERIOD"].max()), "max TIME_PERIOD"),
    "nga_2015_musd": cp(round(nga / 1e6), "total for (NGA, 2015) / 1e6, rounded", tol=1),
    # Step 7: Mainland only
    "mainland_years": cp(mainland_years, "country-years in best with a CHN row"),
    # Step 8: Macao-only totals
    "macao_only_years": cp(len(macao_only), "country-years whose only counterpart in best is MAC"),
    "macao_only_zero": cp(macao_only_zero, "of those, how many totals are exactly 0"),
    "combined_after_rule": cp(len(total) - len(macao_only),
                              "country_years - macao_only_years: non-null CHN+HKG+MAC totals after blanking Macao-only "
                              "(matches the pipeline's fdi_stock_chn_hkg_mac_usd count)"),
    # Step 9: do the two sides agree?
    "pairs_both_positive": cp(len(both), "inner join O and SCC on (COUNTRY, COUNTERPART_COUNTRY, TIME_PERIOD), both > 0"),
    "ratio_median": cp(round(float((both["s"] / both["o"]).median()), 2), "median of SCC / O on those pairs", tol=0.005),
}
write_checkpoints(__file__, "china_fdi", CP)
