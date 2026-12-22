"""Try to recover project rows for document P-codes missing from the `project` table.

Input : draft/docs_only_project_id.csv  (P-codes found in look_wb_api_documents.projn, not in SQL project)
Output: draft/api_recover_raw.jsonl      (one API project per line, all fields)
        draft/api_recover_project.csv    (same columns as the WB Excel, WB_EXPECTED_COL in
                                          database/insert_sql/country_project/config.py, so it can go
                                          through the existing project pipeline)
Adapted from wb_cn_lending_old/attempt1/database/insert_sqlalchemy/function.py::get_project.
Run from repo root:  py -3.14 workbench/2026-12-03-insert_documents_sloppy/draft/api_recover_project.py
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://search.worldbank.org/api/v3/projects"
DRAFT = Path("workbench/2026-12-03-insert_documents_sloppy/draft")
BATCH = 50  # ids per request, joined with "^"

# same order as config.WB_EXPECTED_COL (the WB Excel columns)
WB_COL = [
    'id', 'regionname', 'countryshortname', 'status', 'last_stage_reached_name',
    'project_name', 'pdo', 'impagency', 'public_disclosure_date', 'boardapprovaldate',
    'loan_effective_date', 'closingdate', 'curr_project_cost', 'curr_ibrd_commitment',
    'idacommamt', 'grantamt', 'curr_total_commitment', 'borrower', 'lendinginstr',
    'envassesmentcategorycode', 'esrc_ovrl_risk_rate', 'supplementprojectflg',
    'cons_serv_reqd_ind', 'proj_last_upd_date', 'projectfinancialtype'
]
# API field to read when it differs from the Excel column name
API_FIELD = {'projectfinancialtype': 'projectfinancialtype_exact'}


def get_batch(ids, retries=5):
    params = {"format": "json", "rows": len(ids), "id": "^".join(ids), "fl": "*"}
    for attempt in range(retries):
        try:
            r = requests.get(URL, params=params, timeout=120)
            if r.status_code == 200:
                return r.json().get("projects", {})
            print(f"HTTP {r.status_code}, attempt {attempt + 1}/{retries}", flush=True)
        except requests.RequestException as e:
            print(f"{type(e).__name__}, attempt {attempt + 1}/{retries}", flush=True)
        time.sleep(15)
    raise RuntimeError(f"batch failed after {retries} tries: {ids[0]}..{ids[-1]}")


def to_row(p):
    row = {}
    for col in WB_COL:
        v = p.get(API_FIELD.get(col, col))
        if isinstance(v, list):
            v = ",".join(map(str, v))
        row[col] = v
    for col in ('boardapprovaldate', 'proj_last_upd_date'):  # API sends ISO timestamps
        if row[col]:
            row[col] = str(row[col])[:10]
    row['major_sectors_json'] = json.dumps(p.get('major_sectors'))  # keep sectors for step 3
    return row


def main():
    ids = pd.read_csv(DRAFT / "docs_only_project_id.csv")["project_id"].tolist()
    found = {}
    t0 = time.time()
    for i in range(0, len(ids), BATCH):
        found.update(get_batch(ids[i:i + BATCH]))
        if (i // BATCH) % 20 == 0:
            print(f"{i + BATCH}/{len(ids)} queried, {len(found)} found, {time.time() - t0:.0f}s", flush=True)
        time.sleep(0.5)

    with open(DRAFT / "api_recover_raw.jsonl", "w", encoding="utf-8") as fh:
        for p in found.values():
            fh.write(json.dumps(p) + "\n")
    pd.DataFrame([to_row(p) for p in found.values()], columns=WB_COL + ['major_sectors_json']) \
        .to_csv(DRAFT / "api_recover_project.csv", index=False)
    print(f"DONE: {len(found)}/{len(ids)} recovered, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
