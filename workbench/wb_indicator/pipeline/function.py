import os
from datetime import date

import pandas as pd
import requests
from sqlalchemy import inspect, text


def _check(ok, msg):
    """Stop the pipeline with a readable message (unlike assert, can't be switched off)."""
    if not ok:
        raise ValueError(msg)


######## read ########

def read_country_set(c_alt_path, c_alt_option, not_a_country):
    """Real-country iso3 codes from country_alternate.csv (the source of the country table)."""
    c_alt = pd.read_csv(c_alt_path, **c_alt_option)
    found = set(not_a_country) - set(c_alt["iso3"].dropna())
    _check(not found, f"NOT_A_COUNTRY codes not in country_alternate (typo?): {found}")
    return set(c_alt["iso3"].dropna()) - set(not_a_country)


def pull_indicator(api, source_id, code, year_min, year_max):
    """One indicator, all economies, all pages."""
    rows, page, pages = [], 1, 1
    while page <= pages:
        r = requests.get(api.format(code=code), timeout=120, params={
            "format": "json", "source": source_id, "date": f"{year_min}:{year_max}",
            "per_page": 20000, "page": page})
        r.raise_for_status()
        body = r.json()
        _check(isinstance(body, list) and len(body) == 2, f"{code}: API error {body}")
        meta, data = body
        pages = meta["pages"]
        for d in data or []:
            rows.append({
                "source_id": source_id,
                "indicator_code": d["indicator"]["id"],
                "indicator_name": d["indicator"]["value"],
                # WGI (source 3) leaves countryiso3code blank and puts the iso3 in country.id
                "iso3": d["countryiso3code"] or d["country"]["id"],
                "country_name": d["country"]["value"],
                "year": int(d["date"]),
                "value": d["value"],
                "lastupdated": meta.get("lastupdated"),
            })
        page += 1
    return pd.DataFrame(rows)


def read_raw(snapshot, fresh_pull, api, indicators, year_min, year_max):
    """Read the saved API snapshot, or pull every indicator and save it."""
    if os.path.exists(snapshot) and not fresh_pull:
        print(f"  reading snapshot {snapshot}")
        return pd.read_csv(snapshot, keep_default_na=False, na_values=[""])
    frames = []
    for source_id, code in indicators:
        df = pull_indicator(api, source_id, code, year_min, year_max)
        print(f"  pulled {code}: {len(df)} rows")
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    os.makedirs(os.path.dirname(snapshot), exist_ok=True)
    raw.to_csv(snapshot, index=False)
    return raw


def post_check_read(raw, indicators):
    """Every requested indicator came back, with values, and nothing extra."""
    want = {code for _, code in indicators}
    got = set(raw["indicator_code"])
    _check(got == want, f"indicators missing {want - got}, unexpected {got - want}")
    empty = [c for c in want if raw.loc[raw["indicator_code"] == c, "value"].notna().sum() == 0]
    _check(not empty, f"indicators with no values at all: {empty}")
    print(f"  {len(raw)} raw rows, {raw['iso3'].nunique()} economies, "
          f"{raw['year'].min()}-{raw['year'].max()}")


######## transform ########

def keep_countries(raw, countries, year_min, year_max):
    """Drop aggregates, regions, non-borrowers and years outside the window."""
    in_set = raw["iso3"].isin(countries)
    in_years = raw["year"].between(year_min, year_max)
    return raw[in_set & in_years].copy()


def post_check_keep_countries(raw, kept, countries):
    """Report what was dropped; flag borrowers the API never returned."""
    print(f"  rows {len(raw)} -> {len(kept)}")
    never = sorted(countries - set(kept["iso3"]))
    print(f"  countries in our list the API never returned: {never}")


def drop_null_values(kept):
    """Long table: a missing value is just a missing row."""
    return kept[kept["value"].notna()].copy()


def post_check_drop_null(kept, values):
    nulls = kept["value"].isna().groupby(kept["indicator_code"]).sum()
    print(f"  null values dropped: {len(kept) - len(values)}")
    print("  nulls per indicator:\n" + nulls[nulls > 0].to_string())


def coverage_report(values, countries, year_min=2000, year_max=2021):
    """Countries with no value at all for an indicator inside the regression window."""
    window = values[values["year"].between(year_min, year_max)]
    for code, grp in window.groupby("indicator_code"):
        missing = sorted(countries - set(grp["iso3"]))
        if missing:
            print(f"  {code}: no {year_min}-{year_max} value for {len(missing)} countries, "
                  f"e.g. {missing[:8]}")


def transform_sql(values, sql_col):
    lookup = (values[["indicator_code", "indicator_name", "source_id"]]
              .drop_duplicates("indicator_code"))
    frames = {"wb_indicator": lookup, "wb_indicator_value": values}
    return {t: frames[t][cols].reset_index(drop=True) for t, cols in sql_col.items()}


######## checks before insert ########

def pre_check_sql_insert(inserts, pk, countries):
    """PK unique and not null, FK iso3 in country, FK indicator_code in lookup."""
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK {cols}")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK {cols}")
    vals = inserts["wb_indicator_value"]
    _check(set(vals["iso3"]) <= countries, "wb_indicator_value.iso3 not in country")
    _check(set(vals["indicator_code"]) <= set(inserts["wb_indicator"]["indicator_code"]),
           "wb_indicator_value.indicator_code not in wb_indicator")
    _check(vals["value"].notna().all(), "wb_indicator_value.value has nulls")
    for t, df in inserts.items():
        print(f"  {t}: {len(df)} rows ready")


def write_out(inserts, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for table, df in inserts.items():
        df.to_csv(os.path.join(out_dir, f"{table}.csv"), index=False)
    print(f"  wrote {list(inserts)} to {out_dir}")


######## insert ########

def check_db_countries(engine, inserts):
    """The DB country table, not just the csv, must hold every iso3 we insert."""
    with engine.connect() as con:
        db = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    bad = set(inserts["wb_indicator_value"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, raw, snapshot):
    as_of = pd.to_datetime(raw["lastupdated"]).max().date()
    return pd.DataFrame([{"source": "wb_indicator", "as_of_date": as_of,
                          "source_file": snapshot,
                          "row_count": len(inserts["wb_indicator_value"])}])


def sql_insert(engine, inserts, load_log, insert_option):
    """Empty the tables, insert, append load_log: one transaction, all or nothing."""
    missing = (set(inserts) | {"load_log"}) - set(inspect(engine).get_table_names())
    _check(not missing, f"tables not in db, run create.sql first: {missing}")
    with engine.begin() as con:
        for table in reversed(list(inserts)):  # children first, for the FKs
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
