import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list from {engine.url.database} ({c.DB_TARGET})")
countries = f.read_country_set(engine, c.NOT_A_COUNTRY)

print("1: read (snapshot or IMF API)")
raw = f.read_raw(c.IMTS_URL, c.IMTS_HEADERS, c.RAW_SNAPSHOT, c.FRESH_PULL)

print("2: check read (columns, indicators, unit)")
f.post_check_read(raw, c.RAW_COL, c.INDICATOR_COL, c.CHINA, c.UNIT_CHECK)

print("3: recode IMF codes, year window")
df = f.recode_and_window(raw, c.ISO3_RECODE, c.YEAR_MIN, c.YEAR_MAX)

print("4: sum Mainland + HK + Macao")
wide = f.sum_china(df, c.INDICATOR_COL)
f.post_check_sum_china(df, wide, c.ISO3_RECODE)

print("5: keep borrowers")
kept = f.keep_countries(wide, countries, list(c.INDICATOR_COL.values()))
f.post_check_keep_countries(wide, kept, countries)

print("6: shape for sql + check")
inserts = f.transform_sql(kept, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"7: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, c.RAW_SNAPSHOT)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("8: check db")
    f.post_sql_insert(engine, inserts)
print("done")
