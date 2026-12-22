import config as c
import function as f
from sqlalchemy import create_engine

engine = create_engine(c.SQL_CON)
print(f"target db: {engine.url.database} ({c.DB_TARGET})")

print("0: read")
country_alt_import, proj_import, wb_header = f.read_country_project_data(
    wb_path=c.WB_PATH,
    wb_option=c.WB_PROJECT_OPTION,
    country_path=c.C_ALT_PATH,
    country_option=c.C_ALT_OPTION
)

print("1: check read")
f.post_check_read_country_project_data(country_alt_import, proj_import, c.WB_EXPECTED_COL)

wb_as_of = f.wb_as_of_date(wb_header, c.WB_AS_OF_PATTERN)
print(f"  WB data as of {wb_as_of}")



print("2: country_alternate, fill iso2")
country_alt_df_clean = f.country_fill_na(country_alt_import, c.ISO2_OVERRIDE)

print("3: check fill")
f.post_check_country_fill_na(country_alt_import, country_alt_df_clean)

print("4: check names unique before join")
f.pre_check_project_join_iso(country_alt_df_clean)

print("5: project join iso")
proj_df_merge = f.project_join_iso(country_alt_df_clean, proj_import)

print("6: check join")
f.post_project_join_iso(proj_import, proj_df_merge)

print("7: country table, WB names")
country = f.country_prefer_proj_name(proj_import, country_alt_df_clean, c.COUNTRY_NAME_OVERRIDE)

print("8: shape for sql")
inserts = f.transform_sql(
    proj_df_merge, country, country_alt_df_clean,
    c.SQL_COL, c.PROJ_NULL_LIKE, c.PROJ_DATE_COL, c.PROJ_BOOL_MAP
)

print("9: check before insert")
f.pre_check_sql_insert(inserts, c.PROJ_CHAR1_COL)

print("10: insert (data + load_log)")
load_log = f.build_load_log(inserts, c.WB_PATH, wb_as_of, c.C_ALT_PATH)
f.sql_insert(engine, inserts, load_log, c.INSERT_OPTION)

print("11: check db")
f.post_sql_insert(engine, inserts)
print("done")