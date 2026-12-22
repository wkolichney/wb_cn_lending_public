"""Regression export: MySQL -> one xlsx with sheets project, ctrl_cy, steel.

Pivots and merges only: never drops rows, filters dates or fills missing values (R does that).
    py main.py                       # writes dataset/export/<today>-project_document_regression.xlsx
    py main.py --out C:/tmp/x.xlsx   # write somewhere else
    py main.py --compare             # also diff against the frozen file in config.FROZEN_PATH
"""
import argparse
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine

import config as c
import function as f

ap = argparse.ArgumentParser()
ap.add_argument("--out", help="output xlsx path (default: dated name in OUT_DIR)")
ap.add_argument("--compare", action="store_true", help="diff the result against config.FROZEN_PATH")
args = ap.parse_args()
out_path = Path(args.out) if args.out else Path(c.OUT_DIR) / f"{datetime.now():{c.OUT_STAMP}}-{c.OUT_NAME}"

f._check(c.SQL_CON, "SQL_CON not set: add it to .env in the repo root")
engine = create_engine(c.SQL_CON)
print(f"source db: {engine.url.database} ({c.DB_TARGET}) -> {out_path}")

print("0: read")
raw = f.read_all(engine, c)

print("1: check read")
f.post_check_read(raw, c)

print("2: documents wide")
docs = f.docs_wide(raw['docs'], c.DOC_SHORT, c.PID_TYPES, c.DOC_FIELD)
f.post_check_docs_wide(raw['docs'], docs, c.DOC_SHORT, c.PID_TYPES, c.DOC_FIELD)

print("3: sectors wide")
sectors = f.sector_wide(raw['sector'], c.SECTOR_FIELD)
f.post_check_sector_wide(raw['sector'], sectors)

print("4: project base (every project kept)")
project = f.merge_check(raw['project'], sectors, ['project_id'], 'sectors')
project = f.merge_check(project, docs, ['project_id'], 'docs')
project = f.add_approval_year(project)

print("5: country-year controls (outer merge)")
sources = {'wb': f.wb_wide(raw['wb'], c.WB_SHORT), 'un': f.un_wide(raw['un'], c.UN_FIELD)}
sources.update({name: raw[name] for name in c.CY_SQL})
ctrl = f.ctrl_cy(sources, c.CY_KEY)
f.post_check_ctrl_cy(sources, ctrl, c.CY_KEY)

print("6: controls and steel onto projects, by approval year")
project = f.merge_check(project, ctrl.rename(columns={'year': 'approval_year'}),
                        ['iso3', 'approval_year'], 'ctrl_cy', validate='many_to_one')
project = f.merge_check(project, raw['steel'].rename(columns={'year': 'approval_year'}),
                        ['approval_year'], 'steel', validate='many_to_one')

print("7: write + read back")
sheets = dict(zip(c.SHEETS, [project, ctrl, raw['steel']]))
back = f.write_xlsx(sheets, out_path)

if args.compare:
    print(f"8: compare with {Path(c.FROZEN_PATH).name}")
    f.compare_to(back, c.FROZEN_PATH)
print("done")
