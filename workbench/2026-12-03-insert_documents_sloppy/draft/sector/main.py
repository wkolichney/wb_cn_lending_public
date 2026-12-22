"""Ticket 3 + 3b: sector_infra, project_sector, project_amount -> wb_proj_doc_slop.
Run:  py -3.14 main.py   (from this folder)
"""
import os
import sys

import pandas as pd
from sqlalchemy import create_engine, text

import config as c
import function as f

engine = create_engine(c.SQL_CON)
print(f"target db: {engine.url.database}")
if engine.url.database != "wb_proj_doc_slop":
    sys.exit("refusing: sloppy workbench writes to wb_proj_doc_slop only")

print("0: create tables")
f.run_create(engine, os.path.join(os.path.dirname(__file__), "create_sql"))

print("1: read")
sector, as_of = f.read_sector(c.WB_PROJ_LOCAL, c.SECTOR_OPTION, c.SECTOR_COL_MAP, c.WB_AS_OF_PATTERN)
print(f"  Sectors sheet: {len(sector)} rows, data as of {as_of}")
with engine.connect() as con:
    project_ids = set(pd.read_sql(text("SELECT project_id FROM project"), con)["project_id"])

print("2: infra lookup")
sector_infra = f.build_sector_infra(c.INFRA_ORIGINAL, c.INFRA_ADDED)
sector_infra_historic = f.build_sector_infra_historic(c.INFRA_HISTORIC)

print("3: check before insert")
f.pre_check_sector(sector, sector_infra, sector_infra_historic, project_ids)

inserts = {"sector_infra": sector_infra.drop(columns="source"),
           "sector_infra_historic": sector_infra_historic, "project_sector": sector}
log = [{"source": "wb_project_sector", "as_of_date": as_of,
        "source_file": f"{c.WB_PROJ_LOCAL}#Sectors", "row_count": len(sector)}]

print("4: project_amount (API)")
if os.path.exists(c.AMOUNT_PATH):
    inserts["project_amount"] = f.read_amount(c.AMOUNT_PATH, project_ids)
    log.append({"source": "wb_project_api_amount", "as_of_date": f.file_date(c.AMOUNT_PATH),
                "source_file": c.AMOUNT_PATH, "row_count": len(inserts["project_amount"])})
else:
    print(f"  skip: {c.AMOUNT_PATH} not there yet")

print("5: insert")
f.sql_insert(engine, inserts, pd.DataFrame(log), c.INSERT_OPTION)

print("6: check db")
f.post_sql_insert(engine, inserts)
print("done")
