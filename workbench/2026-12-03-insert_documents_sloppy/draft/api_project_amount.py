"""Pull totalamt + lendprojectcost for every project from the WB projects API.

Why: R filter F8c needs `totalamt`; regression5 had `totalamt` and `lendprojectcost`,
but wb_project.xlsx (and so the SQL `project` table) has neither.
Output: draft/api_project_amount.csv  (project_id, totalamt, lendprojectcost)
Run from repo root:  py -3.14 workbench/2026-12-03-insert_documents_sloppy/draft/api_project_amount.py
"""
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://search.worldbank.org/api/v3/projects"
OUT = Path("workbench/2026-12-03-insert_documents_sloppy/draft/api_project_amount.csv")
ROWS = 500
FIELDS = ["id", "totalamt", "lendprojectcost"]


def get_page(os_, retries=5):
    params = {"format": "json", "rows": ROWS, "os": os_, "fl": ",".join(FIELDS)}
    for attempt in range(retries):
        try:
            r = requests.get(URL, params=params, timeout=120)
            if r.status_code == 200:
                return r.json()
            print(f"HTTP {r.status_code} at os={os_}, attempt {attempt + 1}/{retries}", flush=True)
        except requests.RequestException as e:
            print(f"{type(e).__name__} at os={os_}, attempt {attempt + 1}/{retries}", flush=True)
        time.sleep(15)
    raise RuntimeError(f"page failed after {retries} tries: os={os_}")


def main():
    first = get_page(0)
    total = int(first["total"])
    rows = list(first["projects"].values())
    for os_ in range(ROWS, total, ROWS):
        rows += list(get_page(os_)["projects"].values())
        print(f"{len(rows)}/{total}", flush=True)
        time.sleep(0.5)

    df = pd.DataFrame(rows).reindex(columns=FIELDS).rename(columns={"id": "project_id"})
    df = df.drop_duplicates("project_id")
    df.to_csv(OUT, index=False)
    print(f"DONE: {len(df)} projects (api total {total})", flush=True)


if __name__ == "__main__":
    main()
