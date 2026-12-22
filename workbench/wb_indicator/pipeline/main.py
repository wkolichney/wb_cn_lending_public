import config as c
import function as f

print("0: country list")
countries = f.read_country_set(c.C_ALT_PATH, c.C_ALT_OPTION, c.NOT_A_COUNTRY)

print("1: read (snapshot or API)")
raw = f.read_raw(c.RAW_SNAPSHOT, c.FRESH_PULL, c.WB_API, c.INDICATORS, c.YEAR_MIN, c.YEAR_MAX)

print("2: check read")
f.post_check_read(raw, c.INDICATORS)

print("3: keep real countries, year window")
kept = f.keep_countries(raw, countries, c.YEAR_MIN, c.YEAR_MAX)
f.post_check_keep_countries(raw, kept, countries)

print("4: drop null values (long table)")
values = f.drop_null_values(kept)
f.post_check_drop_null(kept, values)

print("5: coverage inside 2000-2021")
f.coverage_report(values, countries)

print("6: shape for sql")
inserts = f.transform_sql(values, c.SQL_COL)

print("7: check before insert")
f.pre_check_sql_insert(inserts, c.PK, countries)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    from sqlalchemy import create_engine
    engine = create_engine(c.SQL_CON)
    print(f"8: insert into {engine.url.database} ({c.DB_TARGET})")
    f.check_db_countries(engine, inserts)
    load_log = f.build_load_log(inserts, raw, c.RAW_SNAPSHOT)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("9: check db")
    f.post_sql_insert(engine, inserts)
print("done")
