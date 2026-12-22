import os
from datetime import date

import pandas as pd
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


def read_agreement(path, cols):
    return pd.read_csv(path, usecols=cols)


def cow_to_iso3(dyads_path, extra):
    """COW code -> iso3, from both sides of the dyads file, plus manual extras."""
    d = pd.read_csv(dyads_path, usecols=["ccode1", "iso3c1", "ccode2", "iso3c2"])
    pairs = pd.concat([d[["ccode1", "iso3c1"]].set_axis(["cow", "iso3"], axis=1),
                       d[["ccode2", "iso3c2"]].set_axis(["cow", "iso3"], axis=1)]).drop_duplicates()
    pairs = pd.concat([pairs, pd.DataFrame({"cow": list(extra), "iso3": list(extra.values())})])
    return pairs.drop_duplicates()


def post_check_cow_map(cow_map):
    """One iso3 per COW code, or the merge would copy rows."""
    multi = cow_map[cow_map.duplicated("cow", keep=False)]
    _check(multi.empty, f"COW codes with more than one iso3: {multi.values.tolist()}")
    _check(cow_map["iso3"].notna().all(), "COW code with blank iso3")
    print(f"  {len(cow_map)} COW codes mapped")


######## transform ########

def keep_counterparts(agree, counterpart, year_min, year_max):
    """Rows where the other side is China or the US; label it."""
    df = agree[agree["ccode2"].isin(counterpart) & agree["year"].between(year_min, year_max)].copy()
    df["counterpart"] = df["ccode2"].map(counterpart)
    return df


def post_check_keep_counterparts(df):
    _check(not df.duplicated(["ccode1", "ccode2", "year"]).any(), "duplicate dyad-years")
    both = df["agree"].notna() & df["IdealPointDistance"].isna()
    print(f"  {len(df)} rows; {both.sum()} have agree but no distance (kept, not dropped): "
          f"{df.loc[both, ['ccode1', 'counterpart', 'year']].values.tolist()}")


def attach_iso3(df, cow_map, iso3_recode):
    out = df.merge(cow_map, left_on="ccode1", right_on="cow", how="left")
    out["iso3"] = out["iso3"].replace(iso3_recode)
    return out


def post_check_attach_iso3(before, after):
    _check(len(before) == len(after), f"COW merge changed row count {len(before)} -> {len(after)}")
    unmapped = sorted(after.loc[after["iso3"].isna(), "ccode1"].unique())
    _check(not unmapped, f"COW codes with no iso3 (add to COW_EXTRA): {unmapped}")
    print(f"  every row has an iso3; {after['iso3'].nunique()} countries")


def keep_countries(df, countries):
    return df[df["iso3"].isin(countries)].copy()


def post_check_keep_countries(df, kept, countries):
    print(f"  rows {len(df)} -> {len(kept)}; dropped non-borrowers: {sorted(set(df['iso3']) - countries)}")
    print(f"  borrowers with no UN row: {sorted(countries - set(kept['iso3']))}")


def transform_sql(kept, rename, sql_col):
    df = kept.rename(columns=rename)
    return {t: df[cols].reset_index(drop=True) for t, cols in sql_col.items()}


######## checks before insert ########

def pre_check_sql_insert(inserts, pk, countries):
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK")
        _check(set(df["iso3"]) <= countries, f"{table}: iso3 not in country")
        _check(df["agree"].between(0, 1).all(), f"{table}: agree outside 0-1")
        print(f"  {table}: {len(df)} rows ready")


def write_out(inserts, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for table, df in inserts.items():
        df.to_csv(os.path.join(out_dir, f"{table}.csv"), index=False)
    print(f"  wrote {list(inserts)} to {out_dir}")


######## insert ########

def check_db_countries(engine, inserts):
    with engine.connect() as con:
        db = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    bad = set(inserts["un_voting"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, path):
    return pd.DataFrame([{"source": "un_voting", "as_of_date": date.fromtimestamp(os.path.getmtime(path)),
                          "source_file": path, "row_count": len(inserts["un_voting"])}])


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
