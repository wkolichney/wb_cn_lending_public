import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"0: country list from {engine.url.database} ({c.DB_TARGET})")
countries = f.read_country_set(engine, c.NOT_A_COUNTRY)

print("1: read (snapshot or IMF DIP API)")
raw = f.read_raw(c.DIP_URL, c.DIP_HEADERS, c.RAW_SNAPSHOT, c.FRESH_PULL)

print("2: check read (columns, perspectives, confidential cells, unit)")
f.post_check_read(raw, c.RAW_COL, c.DV_PREFERENCE, c.CHINA, c.VALUE_RANGE)

print("2b: validate: China's reports (SCC) vs host reports (O) where both exist")
pairs, filled = f.perspective_pairs(raw, c.ISO3_RECODE, countries, c.EXCLUDE_HOST, c.YEAR_MIN, c.YEAR_MAX)
f.validate_perspectives(pairs, filled, c.AGREE_BANDS, c.MIN_LOG_CORR, c.OUT_DIR)

print("3: host-reported, else China-side, per counterpart")
best = f.pick_perspective(raw, c.DV_PREFERENCE)
f.post_check_pick(raw, best)

print("4: two definitions: Mainland + HK + Macao (summed) and Mainland only; year window, recode")
total = f.sum_china(best, c.ISO3_RECODE, c.YEAR_MIN, c.YEAR_MAX, c.CHINA, c.MAINLAND, c.NEED_ONE_OF)
f.post_check_sum(best, total, c.MAINLAND, c.NEED_ONE_OF)

print("5: keep borrowers")
kept = f.keep_countries(total, countries, c.EXCLUDE_HOST)
f.post_check_keep_countries(total, kept, countries, c.EXCLUDE_HOST)

print("6: shape for sql + check")
inserts = f.transform_sql(kept, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK, c.NOT_NULL, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    print(f"7: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    f.check_db_columns(engine, inserts)
    load_log = f.build_load_log(inserts, c.RAW_SNAPSHOT)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("8: check db")
    f.post_sql_insert(engine, inserts)
print("done")
