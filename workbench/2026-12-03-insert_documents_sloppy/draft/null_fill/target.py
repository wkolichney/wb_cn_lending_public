"""Target (ceiling): WB projects in scope if every country-year control were populated.
Built from CURRENT data (wb_proj_doc_slop + today's documents pull), not regression5.
Scope = R's non-control filters: approved 2000-2021, real country, totalamt, sector_1 infra flag,
PID date (any of 3 types) -> prep time, env risk (Safeguards A/B/C, else ESF H/S/M/L).
Run:  py -3.14 target.py   (from this folder)
"""
import contextlib
import io

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    import recovery_report as rr
rs, eng = rr.rs, rr.eng

p = pd.read_sql("SELECT project_id, iso3, status, boardapprovaldate, envassesmentcategorycode, "
                "esrc_ovrl_risk_rate FROM project", eng)
amt = pd.read_sql("SELECT project_id, totalamt FROM project_amount", eng)
ps = pd.read_sql("SELECT project_id, major_sector_name, sector_name, sector_percent FROM project_sector", eng)
si = pd.read_sql("SELECT major_sector_name, is_infra FROM sector_infra", eng)
sh = pd.read_sql("SELECT sector_name, is_infra AS is_infra_h FROM sector_infra_historic", eng)

# sector_1 = major sector with the largest summed pct; its infra flag (historic sub-sector map first)
ps = ps.merge(si, on="major_sector_name", how="left").merge(sh, on="sector_name", how="left")
ps["infra"] = ps["is_infra_h"].fillna(ps["is_infra"])
ps["w"] = ps["sector_percent"] * ps["infra"]
g = ps.groupby(["project_id", "major_sector_name"]).agg(pct=("sector_percent", "sum"), w=("w", "sum"))
g["infra"] = (g["w"] / g["pct"].replace(0, np.nan)) >= 0.5      # majority of the major sector's pct
s1 = g.reset_index().sort_values(["project_id", "pct"], ascending=[True, False]).drop_duplicates("project_id")
s1 = s1.set_index("project_id")["infra"]

# PID any: first doc date per project
docs = rr.docs[rr.docs["docty"].isin(rr.PID_ANY)]
pid_first = docs.groupby("project_id")["docdt"].min()

d = p.merge(amt, on="project_id", how="left")
d["year"] = pd.to_datetime(d["boardapprovaldate"]).dt.year
d["sector1_infra"] = d["project_id"].map(s1)
d["pid_first"] = d["project_id"].map(pid_first)
d["prep_days"] = (pd.to_datetime(d["boardapprovaldate"]) - d["pid_first"]).dt.days
esf = d["esrc_ovrl_risk_rate"].map({"H": 3, "S": 3, "M": 2, "L": 1})
d["env"] = d["envassesmentcategorycode"].map({"A": 3, "B": 2, "C": 1}).fillna(esf)

steps, cur = [], d
def step(label, mask):
    global cur
    lost = int((~mask).sum()); cur = cur[mask]
    steps.append((label, len(cur), -lost))

steps.append(("all WB projects in `project`", len(d), 0))
step("approved 2000-2021", cur["year"].between(2000, 2021))
step("not Dropped (status)", cur["status"] != "Dropped")
step("real country (not WB region / multi-country)", cur["iso3"].notna() & ~cur["iso3"].isin(rs.WB_AGGREGATES))
step("has totalamt (API)", cur["totalamt"].notna() & (cur["totalamt"] > 0))
step("has sector_1 infra flag", cur["sector1_infra"].notna())
step("has a PID date (any of 3 types)", cur["pid_first"].notna())
step("prep time >= 0 (PID before approval)", cur["prep_days"] >= 0)
cap = cur["prep_days"].quantile(0.99)
step(f"prep time under R's 1% cap ({cap:.0f} days)", cur["prep_days"] <= cap)
step("env risk (Safeguards, else ESF)", cur["env"].notna())

out = pd.DataFrame(steps, columns=["scope filter (cumulative)", "projects", "lost here"])
print(out.to_string(index=False))
t = cur
print(f"\nTARGET (all controls populated): {len(t)} projects | infra sector_1: {int(t['sector1_infra'].sum())}, "
      f"non-infra: {int((~t['sector1_infra'].astype(bool)).sum())} | countries: {t['iso3'].nunique()}")
print("by approval year:", t["year"].value_counts().sort_index().to_dict())
dropped_in_window = d[d["year"].between(2000, 2021) & (d["status"] == "Dropped")]
print(f"\nnote: Dropped projects with an approval date 2000-2021: {len(dropped_in_window)}")
print("regional / multi-country projects 2000-2021 (no country controls possible):",
      int((d["year"].between(2000, 2021) & (d["status"] != "Dropped")
           & (d["iso3"].isna() | d["iso3"].isin(rs.WB_AGGREGATES))).sum()))
