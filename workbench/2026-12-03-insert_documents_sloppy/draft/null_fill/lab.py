"""Helper for play.ipynb: load the data once, then count projects in the regression for any
combination of switches. Every switch is independent.

Base: regression5 through the Python copy of R's filters (r_sample.py), prep-time model, Spec B.
Replacement data: wb_proj_doc_slop (democracy, wdi_indicator, dsa_credit, credit_lookup, project)
and look_wb_api_documents.xlsx (cached as _cache/docs.parquet).
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                                   # wb_cn_lending
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "dsa_sp"))
import r_sample as rs                                    # noqa: E402
from carry_forward import carry_forward                  # noqa: E402

# ── switches: R today ─────────────────────────────────────────────────────────
R_TODAY = dict(
    pid_any=False,       # True: PID/ISDS + Program Information Document also count as a PID
    esf=False,           # True: ESF risk rating where env category A/B/C is missing
    vdem=False,          # True: V-Dem v2x_polyarchy replaces polity2
    wdi_oil_gas=False,   # True: WDI oil/gas rents replace zero-filled Ross-Mahdavi
    dac_fill="zero",     # "zero" (R today) | "none" (null stays null) | "eligible" (0 only if not ODA-eligible)
    dac_asinh=False,     # True: asinh(x) instead of log(x + 1), keeps negative net ODA
    sp_dsa="zero",       # "zero" (R today) | "dummies" | "drop" (carry-forward, drop nulls) | "backfill" (then drop)
    trade="R",           # "R" (regression5) | "wdi" (+ 2026 WDI re-pull) | "bop" (+ WDI, then BoP)
)
OPTIONS = {"dac_fill": ("zero", "none", "eligible"),
           "sp_dsa": ("zero", "dummies", "drop", "backfill"),
           "trade": ("R", "wdi", "bop")}

PID_ANY = ["Project Information Document", "Project Information and Integrated Safeguards Data Sheet",
           "Program Information Document"]
KEY = dict(left_on=["wb_iso3", "approval_year"], right_on=["_i", "_y"], how="left")

# ── load once ─────────────────────────────────────────────────────────────────
load_dotenv(ROOT / ".env")
eng = create_engine(os.getenv("SQL_CON_SLOP"))

raw0 = rs.load_export("reg5").merge(
    pd.read_sql("SELECT project_id, esrc_ovrl_risk_rate FROM project", eng), on="project_id", how="left")

_docs_cache = HERE / "_cache" / "docs.parquet"
if not _docs_cache.exists():
    x = pd.read_excel(ROOT / "dataset/import/api/look_wb_api_documents.xlsx", usecols=["docty", "projn", "docdt"])
    x.astype("string").to_parquet(_docs_cache)
docs = pd.read_parquet(_docs_cache)
docs["project_id"] = docs["projn"].str.findall(r"P\d{6}")
docs = docs.explode("project_id").dropna(subset=["project_id"])
docs["docdt"] = pd.to_datetime(docs["docdt"].astype(str).str[:10], errors="coerce")

# country-year replacement data, one table
dem = pd.read_sql("SELECT iso3, year, v2x_polyarchy AS vdem FROM democracy", eng)
w = (pd.read_sql("SELECT iso3, year, indicator_code, value FROM wdi_indicator", eng)
     .pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index())
w["trade_bop"] = (w["BX.GSR.GNFS.CD"] + w["BM.GSR.GNFS.CD"]) / w["NY.GDP.MKTP.CD"] * 100
w = w.rename(columns={"NY.GDP.PETR.RT.ZS": "oil_rent", "NY.GDP.NGAS.RT.ZS": "gas_rent",
                      "NE.TRD.GNFS.ZS": "trade_wdi"})[["iso3", "year", "oil_rent", "gas_rent", "trade_wdi", "trade_bop"]]

dc = pd.read_sql("SELECT d.iso3, d.year, d.dsa, l.s_p AS sp FROM dsa_credit d "
                 "LEFT JOIN credit_lookup l USING (credit_id)", eng)
iso = pd.read_sql("SELECT iso3 FROM country", eng)["iso3"]
grid = pd.MultiIndex.from_product([iso, range(2000, 2027)], names=["iso3", "year"]).to_frame(index=False)
g = grid.merge(dc, on=["iso3", "year"], how="left").sort_values(["iso3", "year"])
cf = carry_forward(g, ["dsa", "sp"])[["iso3", "year", "dsa", "sp"]].rename(columns={"dsa": "dsa_cf", "sp": "sp_cf"})
bf = g.copy()
for col in ["dsa", "sp"]:
    bf[col] = bf.groupby("iso3")[col].ffill()
    bf[col] = bf.groupby("iso3")[col].bfill()
bf = bf[["iso3", "year", "dsa", "sp"]].rename(columns={"dsa": "dsa_bf", "sp": "sp_bf"})

cy = (dem.merge(w, on=["iso3", "year"], how="outer").merge(cf, on=["iso3", "year"], how="outer")
      .merge(bf, on=["iso3", "year"], how="outer").rename(columns={"iso3": "_i", "year": "_y"}))

# DAC ODA eligibility, inferred from the DAC data (official OECD list not on this machine).
# Null DAC for a real country -> not ODA-eligible, unless it sits between two DAC years (a real hole).
_r = raw0.assign(year=pd.to_datetime(raw0["boardapprovaldate"]).dt.year)
_yrs = (_r.dropna(subset=["dac_oda_received"]).groupby("iso3")["year"].agg(["min", "max"]))


def _dac_not_eligible(iso3, year):
    if pd.isna(iso3) or iso3 in rs.WB_AGGREGATES:
        return False                       # region: no country data at all
    if iso3 not in _yrs.index:
        return True                        # never in DAC data
    lo, hi = _yrs.loc[iso3, "min"], _yrs.loc[iso3, "max"]
    return not (lo < year < hi)            # before first / after last DAC year


_base_cache = {}


def _base(pid_any, esf):
    k = (pid_any, esf)
    if k not in _base_cache:
        raw = raw0
        if pid_any:   # fill ONLY null PID dates from the new documents file
            dd = docs[docs["docty"].isin(PID_ANY)].groupby("project_id")["docdt"]
            raw = raw0.merge(dd.min().rename("_f"), left_on="project_id", right_index=True, how="left") \
                      .merge(dd.max().rename("_l"), left_on="project_id", right_index=True, how="left")
            f, l = "project_information_document_first_date", "project_information_document_last_date"
            raw[f] = pd.to_datetime(raw[f]).fillna(raw["_f"])
            raw[l] = pd.to_datetime(raw[l]).fillna(raw["_l"])
        reg = rs.build_reg_df(raw, env="combined" if esf else "abc").reset_index(drop=True)
        reg = reg.merge(cy, **KEY).drop(columns=["_i", "_y"])
        reg["dac_not_eligible"] = [_dac_not_eligible(i, y) for i, y in zip(reg["wb_iso3"], reg["approval_year"])]
        _base_cache[k] = reg
    return _base_cache[k].copy()


# ── build one scenario ────────────────────────────────────────────────────────
def build(**switches):
    """Return (data, controls) for one scenario. Unset switches stay at R today."""
    bad = set(switches) - set(R_TODAY)
    if bad:
        raise ValueError(f"unknown switch: {bad}. Switches are: {list(R_TODAY)}")
    s = {**R_TODAY, **switches}
    for k, ok in OPTIONS.items():
        if s[k] not in ok:
            raise ValueError(f"{k} must be one of {ok}, got {s[k]!r}")

    d = _base(s["pid_any"], s["esf"])
    ctrls = list(rs.DROP_CONTROLS)

    if s["vdem"]:
        d["polity2"] = d["vdem"]
    if s["wdi_oil_gas"]:   # no zero-fill, so a null now drops the row
        d["log_oil_prod"], d["log_gas_prod"] = d["oil_rent"], d["gas_rent"]
        ctrls += ["log_oil_prod", "log_gas_prod"]

    oda = d["dac_oda_received"].astype(float)
    if s["dac_fill"] == "zero":
        oda = oda.fillna(0)
    elif s["dac_fill"] == "eligible":
        oda = oda.where(~(oda.isna() & d["dac_not_eligible"]), 0.0)
    d["not_oda_eligible"] = (d["dac_oda_received"].isna() & d["dac_not_eligible"]).astype(int)
    d["dac_oda_log"] = np.arcsinh(oda) if s["dac_asinh"] else rs._log1p_r(oda)

    if s["sp_dsa"] == "dummies":   # rows kept: rating 0 + unrated dummy, DSA "not assessed" category
        d["sp_rating_num"] = d["sp_cf"].map(rs.SP_MAP).fillna(0)
        d["sp_unrated"] = d["sp_cf"].isna().astype(int)
        d["dsa_not_assessed"] = d["dsa_cf"].isna().astype(int)
    elif s["sp_dsa"] == "drop":
        ctrls += ["sp_cf", "dsa_cf"]
    elif s["sp_dsa"] == "backfill":
        ctrls += ["sp_bf", "dsa_bf"]

    if s["trade"] in ("wdi", "bop"):
        d["trade_pct_gdp"] = d["trade_pct_gdp"].fillna(d["trade_wdi"])
    if s["trade"] == "bop":
        d["trade_pct_gdp"] = d["trade_pct_gdp"].fillna(d["trade_bop"])
    return d, ctrls


def count(**switches):
    """Projects in the regression for one scenario."""
    d, c = build(**switches)
    return len(rs.model_sample(d, "prep", c))


def compare(scenarios):
    """scenarios = {"name": {switches}, ...}  ->  one row per scenario."""
    rows = [{"scenario": name, "projects": count(**sw)} for name, sw in scenarios.items()]
    out = pd.DataFrame(rows)
    out["vs R today"] = out["projects"] - count()
    return out


def walk(steps):
    """steps = [("label", {switches to turn on}), ...], applied one after another."""
    s, rows = {}, []
    for label, sw in steps:
        s = {**s, **sw}
        n = count(**s)
        rows.append({"edit": label, "projects": n, "change": n - rows[-1]["projects"] if rows else 0})
    return pd.DataFrame(rows)


def blockers(**switches):
    """Among projects that reach the control stage: nulls per control, and how many projects
    have ONLY that control null (= projects you'd get back by fixing just that one)."""
    d, c = build(**switches)
    base = d[d["log_prep_time"].notna() & d["env_risk_num"].notna()]
    nul = base[c].isna()
    only = nul[nul.sum(axis=1) == 1]
    out = pd.DataFrame({"null": nul.sum(), "only_this_null": only.sum()})
    return out[out["null"] > 0].sort_values("only_this_null", ascending=False)
