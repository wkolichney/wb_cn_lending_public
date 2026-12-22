import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list + name lookup from {engine.url.database} ({c.DB_TARGET})")
countries, name_to_iso3 = f.read_country(engine, c.NOT_A_COUNTRY)

print("1: read UCDP")
raw = f.read_ucdp(c.UCDP_PATH, c.UCDP_COL)
f.post_check_read(raw)

print("2: one row per location country")
df = f.explode_location(raw, c.LOCATION_SEP, c.YEAR_MIN, c.YEAR_MAX)
f.post_check_explode(df)

print("3: names -> iso3 (stops on any unexpected unmatched name)")
df = f.attach_iso3(df, c.UCDP_NAME_FIX, name_to_iso3, c.EXPECTED_UNMATCHED)
f.post_check_attach(df, countries)

print("4: shape for sql + check")
inserts = f.transform_sql(df, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"5: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, c.UCDP_PATH)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("6: check db")
    f.post_sql_insert(engine, inserts)
print("done")
