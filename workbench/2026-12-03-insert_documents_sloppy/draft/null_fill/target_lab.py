"""Helper for target.ipynb: how many WB projects are in scope per our methodology, if every
country-year control were populated (the ceiling). Every switch is independent.

Built from CURRENT data (wb_proj_doc_slop + today's documents pull), not regression5, except
pid_source="today+reg5", which also uses regression5's PID dates where today's pull has none.
Scope = R's non-control filters (same as target.py).
"""
import numpy as np
import pandas as pd

import lab

rs, eng = lab.rs, lab.eng

T_DEFAULT = dict(
    year_min=2000, year_max=2021,   # R's approval-year window
    dropped="exclude",     # "exclude": drop status == Dropped | "keep" (as R does: it never filters status)
    amount="totalamt",     # "totalamt": IBRD/IDA commitment > 0 (R) | "any": also grant-only (curr_total_commitment > 0)
    pid_any=True,          # True: PID/ISDS + Program Information Document also count as a PID
    pid_source="today",    # "today": documents pull only | "today+reg5": also regression5's PID dates
    esf=True,              # True: ESF rating where env A/B/C is missing
    infra_only=False,      # True: only projects whose main sector is infrastructure
)
T_OPTIONS = {"dropped": ("exclude", "keep"), "amount": ("totalamt", "any"),
             "pid_source": ("today", "today+reg5")}

# ── load once ─────────────────────────────────────────────────────────────────
p = pd.read_sql("SELECT project_id, iso3, status, boardapprovaldate, curr_total_commitment, "
                "envassesmentcategorycode, esrc_ovrl_risk_rate FROM project", eng)
amt = pd.read_sql("SELECT project_id, totalamt FROM project_amount", eng)
ps = pd.read_sql("SELECT project_id, major_sector_name, sector_name, sector_percent FROM project_sector", eng)
si = pd.read_sql("SELECT major_sector_name, is_infra FROM sector_infra", eng)
sh = pd.read_sql("SELECT sector_name, is_infra AS is_infra_h FROM sector_infra_historic", eng)

# sector_1 = major sector with the largest summed pct; infra if most of its pct is infra
ps = ps.merge(si, on="major_sector_name", how="left").merge(sh, on="sector_name", how="left")
ps["infra"] = ps["is_infra_h"].fillna(ps["is_infra"])
ps["w"] = ps["sector_percent"] * ps["infra"]
g = ps.groupby(["project_id", "major_sector_name"]).agg(pct=("sector_percent", "sum"), w=("w", "sum"))
g["infra"] = (g["w"] / g["pct"].replace(0, np.nan)) >= 0.5
s1 = (g.reset_index().sort_values(["project_id", "pct"], ascending=[True, False])
      .drop_duplicates("project_id").set_index("project_id")["infra"])

d0 = p.merge(amt, on="project_id", how="left")
d0["year"] = pd.to_datetime(d0["boardapprovaldate"]).dt.year.astype("Int64")
d0["sector1_infra"] = d0["project_id"].map(s1)

_pid_types = {True: lab.PID_ANY, False: lab.PID_ANY[:1]}
_today = {k: lab.docs[lab.docs["docty"].isin(v)].groupby("project_id")["docdt"].min() for k, v in _pid_types.items()}
_reg5 = (lab.raw0.dropna(subset=["project_information_document_first_date"])
         .assign(f=lambda x: pd.to_datetime(x["project_information_document_first_date"]))
         .groupby("project_id")["f"].min())


def _check(s):
    bad = set(s) - set(T_DEFAULT)
    if bad:
        raise ValueError(f"unknown switch: {bad}. Switches are: {list(T_DEFAULT)}")
    s = {**T_DEFAULT, **s}
    for k, ok in T_OPTIONS.items():
        if s[k] not in ok:
            raise ValueError(f"{k} must be one of {ok}, got {s[k]!r}")
    return s


def funnel(**switches):
    """Step-by-step scope filters: projects left and projects lost at each one."""
    s = _check(switches)
    d = d0.copy()
    pid = d["project_id"].map(_today[s["pid_any"]])
    if s["pid_source"] == "today+reg5":
        pid = pid.fillna(d["project_id"].map(_reg5))
    d["pid_first"] = pid
    d["prep_days"] = (pd.to_datetime(d["boardapprovaldate"]) - d["pid_first"]).dt.days
    env = d["envassesmentcategorycode"].map({"A": 3, "B": 2, "C": 1})
    if s["esf"]:
        env = env.fillna(d["esrc_ovrl_risk_rate"].map({"H": 3, "S": 3, "M": 2, "L": 1}))
    d["env"] = env
    has_amt = d["totalamt"].fillna(0) > 0
    if s["amount"] == "any":
        has_amt |= d["curr_total_commitment"].fillna(0) > 0

    steps, cur = [("all WB projects in `project`", len(d), 0)], d

    def step(label, mask):
        nonlocal cur
        steps.append((label, int(mask.sum()), -int((~mask).sum())))
        cur = cur[mask]

    step(f"approved {s['year_min']}-{s['year_max']}", cur["year"].between(s["year_min"], s["year_max"]))
    if s["dropped"] == "exclude":
        step("not Dropped (status)", cur["status"] != "Dropped")
    step("real country (not region / multi-country)", cur["iso3"].notna() & ~cur["iso3"].isin(rs.WB_AGGREGATES))
    step("has an amount" + (" (incl. grant-only)" if s["amount"] == "any" else " (IBRD/IDA)"), has_amt[cur.index])
    step("has sector_1 infra flag", cur["sector1_infra"].notna())
    if s["infra_only"]:
        step("main sector is infrastructure", cur["sector1_infra"].astype(bool))
    step("has a PID date", cur["pid_first"].notna())
    step("prep time >= 0 (PID before approval)", cur["prep_days"] >= 0)
    cap = cur["prep_days"].quantile(0.99)
    step(f"prep time under 1% cap ({cap:.0f} days)", cur["prep_days"] <= cap)
    step("env risk" + (" (Safeguards, else ESF)" if s["esf"] else " (Safeguards A/B/C)"), cur["env"].notna())
    out = pd.DataFrame(steps, columns=["scope filter (cumulative)", "projects", "lost here"])
    out.attrs["rows"] = cur
    return out


def target(**switches):
    """The ceiling: projects in scope if every control were populated."""
    return int(funnel(**switches)["projects"].iloc[-1])


def projects(**switches):
    """The in-scope projects themselves (one row each)."""
    return funnel(**switches).attrs["rows"]


def compare(scenarios):
    """scenarios = {"name": {switches}, ...} -> one row per scenario."""
    rows = []
    for name, sw in scenarios.items():
        t = projects(**sw)
        rows.append({"scenario": name, "target": len(t), "infra sector_1": int(t["sector1_infra"].astype(bool).sum()),
                     "countries": t["iso3"].nunique()})
    return pd.DataFrame(rows)
