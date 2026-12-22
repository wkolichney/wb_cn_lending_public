import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list from {engine.url.database} ({c.DB_TARGET})")
countries = f.read_country_set(engine, c.NOT_A_COUNTRY)

print("1: read agreement scores + COW map")
agree = f.read_agreement(c.AGREE_PATH, c.AGREE_COL)
cow_map = f.cow_to_iso3(c.DYADS_PATH, c.COW_EXTRA)
f.post_check_cow_map(cow_map)

print("2: keep China / US dyads, year window")
dyads = f.keep_counterparts(agree, c.COUNTERPART, c.YEAR_MIN, c.YEAR_MAX)
f.post_check_keep_counterparts(dyads)

print("3: COW -> iso3")
with_iso = f.attach_iso3(dyads, cow_map, c.ISO3_RECODE)
f.post_check_attach_iso3(dyads, with_iso)

print("4: keep borrowers")
kept = f.keep_countries(with_iso, countries)
f.post_check_keep_countries(with_iso, kept, countries)

print("5: shape for sql + check")
inserts = f.transform_sql(kept, c.RENAME, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"6: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, c.AGREE_PATH)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("7: check db")
    f.post_sql_insert(engine, inserts)
print("done")
