import config as c
import function as f

print("1: read (snapshot or API)")
body = f.read_raw(c.STEEL_URL, c.RAW_SNAPSHOT, c.FRESH_PULL)

print("2: check read (unit, columns)")
records = f.post_check_read(body, c.EXPECTED_UNIT, c.EXPECTED_COL)

print("3: strings -> numbers")
steel = f.to_numeric(records, c.RENAME)
f.post_check_numeric(steel, c.CHINA_MT_RANGE)

print("4: check the export broadcast (no ffill)")
wide = f.steel_wide_for_export(steel, year_min=2000)
f.post_check_wide_broadcast(wide)

print("5: shape for sql + check")
inserts = f.transform_sql(steel, c.SQL_COL)
f.pre_check_sql_insert(inserts, c.PK)
f.write_out(inserts, c.OUT_DIR)

if c.DRY_RUN:
    print("DRY_RUN: stopping before the database")
else:
    from sqlalchemy import create_engine
    engine = create_engine(c.SQL_CON)
    print(f"6: insert into {engine.url.database} ({c.DB_TARGET})")
    load_log = f.build_load_log(inserts, body, c.RAW_SNAPSHOT)
    f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)
    print("7: check db")
    f.post_sql_insert(engine, inserts)
print("done")
