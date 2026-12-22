import io
import os
from datetime import date

import numpy as np
import pandas as pd
import requests
from sqlalchemy import inspect, text


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


######## read ########

def read_country_set(engine, not_a_country):
    """Real-country iso3 codes from the MySQL country table (DB_TARGET), minus WB regions."""
    with engine.connect() as con:
        iso3 = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    found = set(not_a_country) - iso3
    _check(not found, f"NOT_A_COUNTRY codes not in the country table (typo?): {found}")
    return iso3 - set(not_a_country)


def read_raw(url, headers, snapshot, fresh_pull):
    if os.path.exists(snapshot) and not fresh_pull:
        print(f"  reading snapshot {snapshot}")
        return pd.read_csv(snapshot, low_memory=False)
    r = requests.get(url, headers=headers, timeout=300)
    r.raise_for_status()
    raw = pd.read_csv(io.StringIO(r.text), low_memory=False)
    os.makedirs(os.path.dirname(snapshot), exist_ok=True)
    raw.to_csv(snapshot, index=False)
    return raw


def post_check_read(raw, raw_col, dv_preference, china, value_range):
    missing = set(raw_col) - set(raw.columns)
    _check(not missing, f"DIP is missing columns: {missing}")
    _check(set(raw["DV_TYPE"]) <= set(dv_preference), f"unexpected DV_TYPE {set(raw['DV_TYPE'])}")
    _check(set(raw["COUNTERPART_COUNTRY"]) <= set(china), "unexpected counterpart")
    _check(not raw.duplicated(["COUNTRY", "COUNTERPART_COUNTRY", "TIME_PERIOD", "DV_TYPE"]).any(),
           "duplicate cell")
    conf = raw["STATUS"].eq("C")
    _check(raw.loc[conf, "OBS_VALUE"].isna().all(), "a confidential (C) cell has a value?")
    v = raw["OBS_VALUE"].dropna()
    _check(v.between(*value_range).all(), f"values outside {value_range}: unit changed?")
    if "STRUCTURE_ID" in raw:   # SDMX 3.0 CSV only; older 2.1 snapshots don't have it
        print(f"  dataflow version: {sorted(raw['STRUCTURE_ID'].dropna().unique())}")
    print(f"  {len(raw)} rows, {raw['TIME_PERIOD'].min()}-{raw['TIME_PERIOD'].max()}; "
          f"{conf.sum()} confidential cells (no value, not the same as 'not reported')")


######## transform ########

def pick_perspective(raw, dv_preference):
    """Per host-counterpart-year: the host's own report (O) if it has a value, else China's side (SCC)."""
    have = raw[raw["OBS_VALUE"].notna()].copy()
    have["rank"] = have["DV_TYPE"].map({dv: i for i, dv in enumerate(dv_preference)})
    best = (have.sort_values("rank")
                .drop_duplicates(["COUNTRY", "COUNTERPART_COUNTRY", "TIME_PERIOD"]))
    return best.drop(columns="rank")


def post_check_pick(raw, best):
    _check(not best.duplicated(["COUNTRY", "COUNTERPART_COUNTRY", "TIME_PERIOD"]).any(), "pick left duplicates")
    print(f"  {len(best)} host-counterpart-years with a value: {best['DV_TYPE'].value_counts().to_dict()}")


######## validation: do China's reports (SCC) track host reports (O)? ########

def perspective_pairs(raw, iso3_recode, countries, exclude_host, year_min, year_max):
    """Every host-counterpart-year where BOTH sides have a value, borrowers only.
    Also tags hosts as frequent / sparse reporters (share of their cells with an O value),
    because the cells we fill with SCC belong mostly to sparse reporters."""
    df = raw[raw["TIME_PERIOD"].between(year_min, year_max)].copy()
    df["iso3"] = df["COUNTRY"].replace(iso3_recode)
    df = df[df["iso3"].isin(countries - set(exclude_host))]
    key = ["iso3", "COUNTERPART_COUNTRY", "TIME_PERIOD"]
    wide = df.pivot_table(index=key, columns="DV_TYPE", values="OBS_VALUE", aggfunc="first").reset_index()
    wide.columns.name = None
    for col in ["O", "SCC"]:
        if col not in wide:
            wide[col] = float("nan")

    o_share = wide.groupby("iso3")["O"].apply(lambda s: s.notna().mean())
    wide["host_reporting"] = wide["iso3"].map(lambda i: "frequent" if o_share[i] >= 0.5 else "sparse")

    pairs = wide.dropna(subset=["O", "SCC"]).copy()
    pos = (pairs["O"] > 0) & (pairs["SCC"] > 0)
    pairs["ratio_scc_o"] = (pairs["SCC"] / pairs["O"]).where(pos)
    pairs["abs_log_ratio"] = np.log(pairs["ratio_scc_o"]).abs()
    pairs["case"] = np.select(
        [pos, (pairs["O"] == 0) & (pairs["SCC"] == 0), (pairs["O"] == 0) | (pairs["SCC"] == 0)],
        ["both_positive", "both_zero", "one_zero"], default="negative_involved")
    filled = wide[wide["O"].isna() & wide["SCC"].notna()]
    return pairs, filled


def _agreement(p, bands):
    """Summary of SCC vs O on cells where both are positive."""
    bp = p[p["case"] == "both_positive"]
    row = {"n_pairs": len(p), "n_both_positive": len(bp),
           "n_one_zero": int((p["case"] == "one_zero").sum()),
           "n_negative_involved": int((p["case"] == "negative_involved").sum())}
    if len(bp) >= 3:
        row["median_ratio_scc_o"] = round(float(bp["ratio_scc_o"].median()), 3)
        row["corr_log"] = round(float(np.corrcoef(np.log(bp["O"]), np.log(bp["SCC"]))[0, 1]), 3)
        for b in bands:
            row[f"share_within_{int(b * 100)}pct"] = round(float((bp["abs_log_ratio"] <= np.log(1 + b)).mean()), 3)
    return row


def validate_perspectives(pairs, filled, bands, min_corr, out_dir):
    """Write the evidence (summary + every pair) and print it. Warns, never stops:
    this is evidence for a decision, not a data error."""
    groups = [("all", pairs)]
    groups += [(f"counterpart={c}", g) for c, g in pairs.groupby("COUNTERPART_COUNTRY")]
    groups += [(f"host={h}", g) for h, g in pairs.groupby("host_reporting")]
    summary = pd.DataFrame([{"group": name, **_agreement(g, bands)} for name, g in groups])

    print(summary.to_string(index=False))
    print(f"  cells we fill with SCC: {len(filled)}; "
          f"{(filled['host_reporting'] == 'sparse').mean():.0%} of them belong to sparse reporters")

    overall = summary.iloc[0]
    if overall.get("corr_log", 0) < min_corr:
        print(f"  WARNING: log correlation {overall.get('corr_log')} < {min_corr}: "
              "China's reports may not stand in for host reports")
    sparse = summary[summary["group"] == "host=sparse"]
    if sparse.empty or sparse.iloc[0]["n_both_positive"] < 30:
        print("  WARNING: few overlap pairs for sparse reporters: the evidence mostly comes from "
              "frequent reporters, while the fill mostly goes to sparse ones")

    os.makedirs(out_dir, exist_ok=True)
    summary.to_csv(os.path.join(out_dir, "fdi_perspective_summary.csv"), index=False)
    (pairs.sort_values("abs_log_ratio", ascending=False)
          .to_csv(os.path.join(out_dir, "fdi_perspective_pairs.csv"), index=False))
    print(f"  wrote fdi_perspective_summary.csv, fdi_perspective_pairs.csv (worst first) to {out_dir}")
    return summary


def _source(dv_types):
    s = set(dv_types)
    return "reported" if s == {"O"} else "derived" if s == {"SCC"} else "mixed"


def sum_china(best, iso3_recode, year_min, year_max, china, mainland, need_one_of):
    """Two definitions of 'China', one row per host-year that has a value for any counterpart:
    - Mainland + HK + Macao: summed. If a counterpart has no value (hidden or not reported),
      the total is a partial sum (a lower bound if the rest are positive); the missing
      counterparts are listed in fdi_chn_hkg_mac_missing (NULL = all three present).
      NULL when none of need_one_of (Mainland, HK) has a value: a Macao-only total is ~always 0
      while Mainland/HK are hidden, so it would read as 'no Chinese FDI' when it's unknown.
    - Mainland only: NULL where Mainland has no value (the total then is HK/Macao only)."""
    best = best[best["TIME_PERIOD"].between(year_min, year_max)].copy()
    best["iso3"] = best["COUNTRY"].replace(iso3_recode)
    key = ["iso3", "TIME_PERIOD"]

    g = best.groupby(key)
    out = g["OBS_VALUE"].sum(min_count=1).rename("fdi_stock_chn_hkg_mac_usd").to_frame()
    out["fdi_source_chn_hkg_mac"] = g["DV_TYPE"].agg(_source)
    have = g["COUNTERPART_COUNTRY"].agg(set)
    out["fdi_chn_hkg_mac_missing"] = have.map(
        lambda s: "+".join(c for c in china if c not in s) or None)
    no_core = ~have.map(lambda s: bool(s & set(need_one_of)))
    out.loc[no_core, ["fdi_stock_chn_hkg_mac_usd", "fdi_source_chn_hkg_mac"]] = None

    ml = best[best["COUNTERPART_COUNTRY"] == mainland].set_index(key)
    out["fdi_stock_chn_usd"] = ml["OBS_VALUE"]
    out["fdi_source_chn"] = ml["DV_TYPE"].map({"O": "reported", "SCC": "derived"})
    return out.reset_index().rename(columns={"TIME_PERIOD": "year"})


def post_check_sum(best, total, mainland, need_one_of):
    """Row counts, the NULLs this step introduces, and that the two columns agree where they must."""
    n_ml = (best["COUNTERPART_COUNTRY"] == mainland).sum()
    _check(not total.duplicated(["iso3", "year"]).any(), "sum left duplicate host-years")
    missing = total["fdi_chn_hkg_mac_missing"].fillna("").str.split("+").map(set)
    no_core = missing.map(lambda m: set(need_one_of) <= m)
    all_null = total["fdi_stock_chn_hkg_mac_usd"].isna()
    _check(all_null.eq(no_core).all(), f"combined total null != (all of {need_one_of} missing)")
    _check(all_null.eq(total["fdi_source_chn_hkg_mac"].isna()).all(), "combined value and its source disagree on null")
    chn_null = total["fdi_stock_chn_usd"].isna()
    _check(chn_null.eq(total["fdi_source_chn"].isna()).all(), "Mainland value and its source disagree on null")
    lists_chn = total["fdi_chn_hkg_mac_missing"].fillna("").str.split("+").map(lambda s: mainland in s)
    _check(chn_null.eq(lists_chn).all(), "Mainland null but not listed as missing (or the reverse)")
    only_ml = total["fdi_chn_hkg_mac_missing"].eq("HKG+MAC")
    _check(np.allclose(total.loc[only_ml, "fdi_stock_chn_hkg_mac_usd"], total.loc[only_ml, "fdi_stock_chn_usd"]),
           "Mainland-only host-years: combined total != Mainland value")
    print(f"  {len(best)} host-counterpart-years (all hosts, {n_ml} Mainland) -> {len(total)} host-years")
    print(f"  NULLs introduced: fdi_stock_chn_usd {chn_null.sum()} (Mainland missing, HK/Macao present); "
          f"fdi_stock_chn_hkg_mac_usd {all_null.sum()} (Mainland and HK both missing: Macao-only total)")
    print(f"  fdi_chn_hkg_mac_missing: {total['fdi_chn_hkg_mac_missing'].value_counts(dropna=False).to_dict()}")


def keep_countries(total, countries, exclude_host):
    return total[total["iso3"].isin(countries - set(exclude_host))].copy()


def post_check_keep_countries(total, kept, countries, exclude_host):
    print(f"  rows {len(total)} -> {len(kept)}")
    print(f"  CHN+HKG+MAC source: {kept['fdi_source_chn_hkg_mac'].value_counts(dropna=False).to_dict()}")
    print(f"  CHN only source:    {kept['fdi_source_chn'].value_counts(dropna=False).to_dict()}")
    print(f"  partial totals (some counterpart missing): {kept['fdi_chn_hkg_mac_missing'].notna().sum()}, "
          f"of which Mainland missing: {kept['fdi_stock_chn_usd'].isna().sum()}")
    print(f"  excluded on purpose: {exclude_host}")
    print(f"  borrowers with no FDI row (2009+): {sorted(countries - set(exclude_host) - set(kept['iso3']))}")


def transform_sql(kept, sql_col):
    return {t: kept[cols].reset_index(drop=True) for t, cols in sql_col.items()}


######## checks before insert ########

def pre_check_sql_insert(inserts, pk, not_null, countries):
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK")
        _check(set(df["iso3"]) <= countries, f"{table}: iso3 not in country")
        nn = df[not_null[table]].isna().sum()
        _check(not nn.any(), f"{table}: null in NOT NULL column: {nn[nn > 0].to_dict()}")
        print(f"  {table}: {len(df)} rows ready; nulls per column: {df.isna().sum()[lambda s: s > 0].to_dict()}")


def write_out(inserts, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for table, df in inserts.items():
        df.to_csv(os.path.join(out_dir, f"{table}.csv"), index=False)
    print(f"  wrote {list(inserts)} to {out_dir}")


######## insert ########

def check_db_countries(engine, inserts):
    with engine.connect() as con:
        db = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    bad = set(inserts["china_fdi"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def check_db_columns(engine, inserts):
    """CREATE TABLE IF NOT EXISTS won't update an old china_fdi (fdi_stock_usd / fdi_source)."""
    insp = inspect(engine)
    for table, df in inserts.items():
        if table not in insp.get_table_names():
            continue
        db_cols = [c["name"] for c in insp.get_columns(table)]
        _check(db_cols == list(df.columns),
               f"{table} in db has {db_cols}, pipeline sends {list(df.columns)}: "
               f"DROP TABLE {table}, then re-run create.sql")


def build_load_log(inserts, snapshot):
    return pd.DataFrame([{"source": "imf_dip", "as_of_date": date.fromtimestamp(os.path.getmtime(snapshot)),
                          "source_file": snapshot, "row_count": len(inserts["china_fdi"])}])


def sql_insert(engine, inserts, load_log, insert_option):
    missing = (set(inserts) | {"load_log"}) - set(inspect(engine).get_table_names())
    _check(not missing, f"tables not in db, run create.sql first: {missing}")
    with engine.begin() as con:
        for table in reversed(list(inserts)):
            con.execute(text(f"DELETE FROM `{table}`"))
        for table, df in inserts.items():
            df.to_sql(table, con=con, **insert_option)
        load_log.to_sql("load_log", con=con, **insert_option)


def post_sql_insert(engine, inserts):
    with engine.connect() as con:
        for table, df in inserts.items():
            n = con.execute(text(f"SELECT COUNT(*) FROM `{table}`")).scalar()
            _check(n == len(df), f"{table}: sent {len(df)} rows, db has {n}")
            print(f"  {table}: {n} rows")
