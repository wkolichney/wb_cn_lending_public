"""Roll WB project sectors up to harmonized major sectors and load
major_sector + project_sector (full refresh), logging the load in load_log.

Run: python main.py
Settings: config.py (which database: DB_TARGET; local xlsx or live url: WB_PATH).
Needs the project table loaded first (approval year + project_id foreign key).
"""
from sqlalchemy import create_engine

import config as c
import function as f


def main():
    if c.SQL_CON is None:
        raise ValueError(f"no connection string for DB_TARGET={c.DB_TARGET!r}; check your .env")
    engine = create_engine(c.SQL_CON)
    print(f"database: {engine.url.database} ({c.DB_TARGET})")

    try:
        print("1. read Sectors sheet")
        sector_import, wb_header = f.read_sector_data(c.WB_PATH, c.WB_SECTOR_OPTION, c.WB_SECTOR_RENAME)
        f.post_check_read_sector_data(sector_import, c.WB_SECTOR_RENAME)
        wb_as_of = f.wb_as_of_date(wb_header, c.WB_AS_OF_PATTERN)
        print(f"  WB data as of {wb_as_of}")

        print("2. add approval year")
        f.pre_check_read_project_year(engine, c.PROJECT_TABLE)
        project_year = f.read_project_year(engine, c.PROJECT_TABLE)
        sector_df = f.add_approval_year(sector_import, project_year)
        f.post_check_add_approval_year(sector_import, sector_df, project_year)

        print("3. remap (Historic)Urban Development by sub sector")
        code_to_name = f.fy17_code_to_name(c.RENAME_MAJOR_SECTOR_FY17_DICT)
        f.pre_check_remap_urban(c.URBAN_DEVELOPMENT_SUBSECTOR_REMAP, code_to_name)
        urban_df = f.remap_urban_subsector(sector_df, c.URBAN_DEVELOPMENT_SUBSECTOR_REMAP, code_to_name)
        f.post_check_remap_urban(sector_df, urban_df, c.URBAN_MAJOR_RAW)

        print("4. rename major sectors (FY17 / 2025)")
        f.pre_check_rename_major_sector(urban_df, c.RENAME_MAJOR_SECTOR_FY17_DICT, c.RENAME_MAJOR_SECTOR_2025_DICT)
        renamed_df = f.rename_major_sector(urban_df, c.RENAME_MAJOR_SECTOR_FY17_DICT,
                                           c.RENAME_MAJOR_SECTOR_2025_DICT, c.TAXONOMY_2025_FIRST_YEAR)
        f.post_check_rename_major_sector(urban_df, renamed_df, c.RENAME_MAJOR_SECTOR_FY17_DICT,
                                         c.RENAME_MAJOR_SECTOR_2025_DICT, c.TAXONOMY_2025_FIRST_YEAR)

        print("5. shape into sql tables")
        f.pre_check_build_sql_tables(renamed_df, c.MAJOR_SECTOR_IS_INFRA,
                                     c.RENAME_MAJOR_SECTOR_FY17_DICT, c.RENAME_MAJOR_SECTOR_2025_DICT)
        tables = f.build_sql_tables(renamed_df, c.MAJOR_SECTOR_IS_INFRA, c.SQL_COL)
        f.post_check_build_sql_tables(renamed_df, tables)

        print("6. insert (full refresh + load_log)")
        f.pre_check_sql_insert(engine, tables, wb_as_of, c.LOAD_LOG_PROJECT_SOURCE)
        load_log = f.build_load_log(tables, c.WB_PATH, wb_as_of, c.LOAD_LOG_SOURCE)
        f.sql_insert(engine, tables, load_log, c.INSERT_OPTION)
        f.post_sql_insert(engine, tables)

        print("done")
        return tables
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
