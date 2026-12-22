import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list from {engine.url.database} ({c.DB_TARGET})")
countries = f.read_country_set(engine, c.NOT_A_COUNTRY)

print("1: read (snapshot or OECD API)")
raw = f.read_raw(c.DAC_URL, c.DAC_PARAMS, c.RAW_SNAPSHOT, c.FRESH_PULL)

print("2: check read (one donor total, one measure, current US$ mn)")
f.post_check_read(raw, c.EXPECTED)

print("3: keep borrowers, year window")
kept, df = f.keep_countries(raw, countries, c.ISO3_RECODE, c.YEAR_MIN, c.YEAR_MAX)
f.post_check_keep_countries(df, kept, countries)

print("4: shape for sql + check")
inserts = f.transform_sql(kept, c.RENAME, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"5: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, c.RAW_SNAPSHOT)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("6: check db")
    f.post_sql_insert(engine, inserts)
print("done")
