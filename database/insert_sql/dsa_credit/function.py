import os
from datetime import date

import pandas as pd
from sqlalchemy import inspect, text


def _check(ok, msg):
    if not ok:
        raise ValueError(msg)


######## read ########

def read_country(engine, not_a_country):
    """Real-country iso3 set (MySQL country) and name -> iso3 (MySQL country_alternate)."""
    with engine.connect() as con:
        iso3 = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
        c_alt = pd.read_sql("SELECT countryshortname, iso3 FROM country_alternate", con)
    found = set(not_a_country) - iso3
    _check(not found, f"NOT_A_COUNTRY codes not in the country table (typo?): {found}")
    c_alt = c_alt[~c_alt["iso3"].isin(not_a_country)]
    _check(c_alt["countryshortname"].is_unique, "country_alternate names not unique")
    return iso3 - set(not_a_country), dict(zip(c_alt["countryshortname"], c_alt["iso3"]))


def read_dsa(path, sheet):
    return pd.read_excel(path, sheet_name=sheet)


def read_rating(path, sheet, rating_col, lookup_col):
    raw = pd.read_excel(path, sheet_name=sheet)
    return raw[rating_col].copy(), raw[list(lookup_col)].copy()


######## DSA ########

def dsa_long(dsa, dsa_values):
    """Wide years -> long; keep cells that hold a rating."""
    year_cols = [c for c in dsa.columns if str(c).isdigit()]
    long = dsa.melt(id_vars="Country", value_vars=year_cols, var_name="year", value_name="dsa")
    long["year"] = long["year"].astype(int)
    long = long.dropna(subset=["dsa"])
    bad = set(long["dsa"]) - set(dsa_values)
    _check(not bad, f"unexpected DSA values: {bad}")
    return long


def dsa_attach_iso3(long, name_to_iso3, expected_unmatched):
    long = long.assign(iso3=long["Country"].map(name_to_iso3))
    unmatched = set(long.loc[long["iso3"].isna(), "Country"])
    surprise = unmatched - expected_unmatched
    _check(not surprise, f"DSA names with no iso3 (add to country_alternate?): {sorted(surprise)}")
    out = long.dropna(subset=["iso3"])
    _check(not out.duplicated(["iso3", "year"]).any(), "two DSA names map to one iso3-year")
    print(f"  DSA: {len(out)} country-years, {out['iso3'].nunique()} countries, "
          f"{out['year'].min()}-{out['year'].max()}; dropped non-borrowers: {sorted(unmatched)}")
    return out[["iso3", "year", "dsa"]]


######## ratings ########

def rating_one_per_country_year(rating):
    """Dyadic file: the rating belongs to the destination, so it must be the same for every
    origin. Check that, then keep one row per (iso3_d, year)."""
    r = rating.dropna(subset=["rating"])
    n = r.groupby(["iso3_d", "year"])["rating"].nunique()
    _check((n == 1).all(), f"rating differs across origins for {n[n > 1].index.tolist()[:5]}")
    one = (r.drop_duplicates(["iso3_d", "year"])
             .rename(columns={"iso3_d": "iso3", "rating": "rating_id"}))
    one["rating_id"] = one["rating_id"].astype(int)
    print(f"  ratings: {len(rating)} dyad rows -> {len(one)} country-years, "
          f"{one['year'].min()}-{one['year'].max()}")
    return one


def parse_lookup(lookup, lookup_col, header):
    lk = lookup.rename(columns=lookup_col).dropna(how="all")
    _check(list(lk.iloc[0][["s_p", "moody", "fitch"]]) == header,
           f"lookup header moved: {list(lk.iloc[0])}")
    lk = lk.iloc[1:].dropna(subset=["rating_id"])
    lk["rating_id"] = lk["rating_id"].astype(int)
    _check(list(lk["rating_id"]) == list(range(1, len(lk) + 1)), "lookup ids not 1..n")
    return lk[["rating_id", "s_p", "moody", "fitch"]].reset_index(drop=True)


######## combine ########

def combine(dsa, rating, countries, year_min, year_max):
    """OUTER merge: DSA only covers LIC-DSF countries, ratings only rated ones.
    A left merge from DSA (attempt0, first version) threw away every market-access rating."""
    both = dsa.merge(rating, on=["iso3", "year"], how="outer")
    both = both[both["iso3"].isin(countries) & both["year"].between(year_min, year_max)]
    both["rating_id"] = both["rating_id"].astype("Int64")
    return both.sort_values(["iso3", "year"]).reset_index(drop=True)


def post_check_combine(both, countries):
    d, r = both["dsa"].notna(), both["rating_id"].notna()
    print(f"  {len(both)} rows: both {(d & r).sum()}, DSA only {(d & ~r).sum()}, rating only {(~d & r).sum()}")
    print(f"  borrowers with neither: {len(countries - set(both['iso3']))} "
          f"(left NA here; never 0 and never 'Low')")


def transform_sql(both, lookup, sql_col):
    frames = {"credit_lookup": lookup, "dsa_credit": both}
    return {t: frames[t][cols].reset_index(drop=True) for t, cols in sql_col.items()}


######## checks before insert ########

def pre_check_sql_insert(inserts, pk, countries):
    for table, cols in pk.items():
        df = inserts[table]
        _check(df[cols].notna().all().all(), f"{table}: null in PK")
        _check(not df.duplicated(cols).any(), f"{table}: duplicate PK")
        print(f"  {table}: {len(df)} rows ready")
    dc = inserts["dsa_credit"]
    _check(set(dc["iso3"]) <= countries, "dsa_credit.iso3 not in country")
    ids = set(dc["rating_id"].dropna())
    _check(ids <= set(inserts["credit_lookup"]["rating_id"]), "rating_id not in credit_lookup")


def write_out(inserts, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for table, df in inserts.items():
        df.to_csv(os.path.join(out_dir, f"{table}.csv"), index=False)
    print(f"  wrote {list(inserts)} to {out_dir} (gitignored: commercial data)")


######## insert ########

def check_db_countries(engine, inserts):
    with engine.connect() as con:
        db = set(pd.read_sql("SELECT iso3 FROM country", con)["iso3"])
    bad = set(inserts["dsa_credit"]["iso3"]) - db
    _check(not bad, f"iso3 not in the database's country table: {sorted(bad)}")


def build_load_log(inserts, dsa_path, rating_path):
    n = len(inserts["dsa_credit"])
    return pd.DataFrame([
        {"source": "imf_dsa", "as_of_date": date.fromtimestamp(os.path.getmtime(dsa_path)),
         "source_file": dsa_path, "row_count": n},
        {"source": "credit_rating_eiu", "as_of_date": date.fromtimestamp(os.path.getmtime(rating_path)),
         "source_file": rating_path, "row_count": n},
    ])


def sql_insert(engine, inserts, load_log, insert_option):
    missing = (set(inserts) | {"load_log"}) - set(inspect(engine).get_table_names())
    _check(not missing, f"tables not in db, run create.sql first: {missing}")
    with engine.begin() as con:
        for table in reversed(list(inserts)):  # dsa_credit before credit_lookup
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
