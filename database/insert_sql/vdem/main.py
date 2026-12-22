import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list from {engine.url.database} ({c.DB_TARGET})")
countries = f.read_country_set(engine, c.NOT_A_COUNTRY)

print("1: read V-Dem (3 value columns)")
raw = f.read_vdem(c.VDEM_PATH, c.VDEM_ID, c.VDEM_COL)

print("2: check read (unique country-year, values 0-1)")
f.post_check_read(raw, c.VDEM_COL)

print("3: keep borrowers, year window")
kept, in_years = f.keep_countries(raw, countries, c.YEAR_MIN, c.YEAR_MAX)
f.post_check_keep_countries(in_years, kept, countries, c.EXPECTED_UNMATCHED)

print("4: nulls")
f.null_report(kept, c.VDEM_COL)

print("5: shape for sql + check")
inserts = f.transform_sql(kept, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"6: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, c.VDEM_PATH, c.VDEM_VERSION)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("7: check db")
    f.post_sql_insert(engine, inserts)
print("done")
