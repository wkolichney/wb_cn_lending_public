import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list + name lookup from {engine.url.database} ({c.DB_TARGET})")
countries, name_to_iso3 = f.read_country(engine, c.NOT_A_COUNTRY)

print("1: read DSA + ratings (ratings are slow: ~800k rows)")
dsa_raw = f.read_dsa(c.DSA_PATH, c.DSA_SHEET)
rating_raw, lookup_raw = f.read_rating(c.RATING_PATH, c.RATING_SHEET, c.RATING_COL, c.LOOKUP_COL)

print("2: DSA wide -> long, names -> iso3")
dsa = f.dsa_long(dsa_raw, c.DSA_VALUES)
dsa = f.dsa_attach_iso3(dsa, name_to_iso3, c.DSA_EXPECTED_UNMATCHED)

print("3: ratings -> one per country-year (checks every origin agrees)")
rating = f.rating_one_per_country_year(rating_raw)
lookup = f.parse_lookup(lookup_raw, c.LOOKUP_COL, c.LOOKUP_HEADER)

print("4: outer merge, borrowers, year window")
both = f.combine(dsa, rating, countries, c.YEAR_MIN, c.YEAR_MAX)
f.post_check_combine(both, countries)

print("5: shape for sql + check")
inserts = f.transform_sql(both, lookup, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"6: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, c.DSA_PATH, c.RATING_PATH)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("7: check db")
    f.post_sql_insert(engine, inserts)
print("done")
