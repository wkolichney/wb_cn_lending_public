"""Recovery report: projects in the R regression and null cells recovered, change by change
(cumulative), on regression5 through the Python copy of R's filters. Prep-time model, Spec B.
Data: wb_proj_doc_slop (democracy, wdi_indicator, dsa_credit, credit_lookup, project) and
look_wb_api_documents.xlsx (cached as parquet in the scratchpad, path below).
Run:  py -3.14 recovery_report.py   (from this folder). Writes recovery_report.csv, recovery_nulls.csv.
"""
import os
import sys

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

import r_sample as rs

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dsa_sp"))
from carry_forward import carry_forward  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = ("C:/Users/wkolichn/AppData/Local/Temp/claude/a8af44354d0f4c96/"
        "7d950fbc-459c-4e46-997b-995dddf4ead5/scratchpad/docs.parquet")
PID_PLAIN = ["Project Information Document"]
PID_ANY = PID_PLAIN + ["Project Information and Integrated Safeguards Data Sheet",
                       "Program Information Document"]
YEARS = range(2000, 2027)

load_dotenv("C:/Users/wkolichn/global_china_initiative/wb_cn_lending/.env")
eng = create_engine(os.getenv("SQL_CON_SLOP"))

# ── inputs ────────────────────────────────────────────────────────────────────
raw0 = rs.load_export("reg5")
proj = pd.read_sql("SELECT project_id, esrc_ovrl_risk_rate FROM project", eng)
raw0 = raw0.merge(proj, on="project_id", how="left")      # ESF rating, for the env option

dem = pd.read_sql("SELECT iso3, year, v2x_polyarchy FROM democracy", eng)
wdi = (pd.read_sql("SELECT iso3, year, indicator_code, value FROM wdi_indicator", eng)
       .pivot_table(index=["iso3", "year"], columns="indicator_code", values="value").reset_index()
       .rename(columns={"NY.GDP.PETR.RT.ZS": "oil_rent", "NY.GDP.NGAS.RT.ZS": "gas_rent"}))
dc = pd.read_sql("SELECT d.iso3, d.year, d.dsa, l.s_p AS sp FROM dsa_credit d "
                 "LEFT JOIN credit_lookup l USING (credit_id)", eng)
iso = pd.read_sql("SELECT iso3 FROM country", eng)["iso3"]
grid = pd.MultiIndex.from_product([iso, YEARS], names=["iso3", "year"]).to_frame(index=False)
cf = carry_forward(grid.merge(dc, on=["iso3", "year"], how="left"), ["dsa", "sp"])

docs = pd.read_parquet(DOCS)
docs["project_id"] = docs["projn"].str.findall(r"P\d{6}")
docs = docs.explode("project_id").dropna(subset=["project_id"])
docs["docdt"] = pd.to_datetime(docs["docdt"].str[:10], errors="coerce")


def pid_dates(types):
    g = docs[docs["docty"].isin(types)].groupby("project_id")["docdt"]
    return g.min().rename("new_first"), g.max().rename("new_last")


def fill_pid(raw, types):
    """Fill ONLY null PID first/last dates in regression5 from the new documents file."""
    first, last = pid_dates(types)
    out = raw.merge(first, left_on="project_id", right_index=True, how="left") \
             .merge(last, left_on="project_id", right_index=True, how="left")
    f, l = "project_information_document_first_date", "project_information_document_last_date"
    was_null = out[f].isna()
    out[f] = pd.to_datetime(out[f]).fillna(out["new_first"])
    out[l] = pd.to_datetime(out[l]).fillna(out["new_last"])
    return out.drop(columns=["new_first", "new_last"]), int((was_null & out[f].notna()).sum())


# ── controls after each change ────────────────────────────────────────────────
def apply_controls(reg, step):
    """Overwrite R-built controls with the replacement data, cumulatively up to `step`."""
    d = reg.reset_index(drop=True)
    k = dict(left_on=["wb_iso3", "approval_year"], right_on=["iso3", "year"], how="left")
    ctrls = list(rs.DROP_CONTROLS)
    if step >= 2:   # V-Dem replaces polity2
        d = d.merge(dem.rename(columns={"iso3": "_i", "year": "_y"}),
                    left_on=k["left_on"], right_on=["_i", "_y"], how="left").drop(columns=["_i", "_y"])
        d["polity2"] = d["v2x_polyarchy"]
    if step >= 3:   # WDI rents replace zero-filled Ross-Mahdavi oil/gas
        d = d.merge(wdi.rename(columns={"iso3": "_i", "year": "_y"}),
                    left_on=k["left_on"], right_on=["_i", "_y"], how="left").drop(columns=["_i", "_y"])
        d["log_oil_prod"], d["log_gas_prod"] = d["oil_rent"], d["gas_rent"]
        ctrls += ["log_oil_prod", "log_gas_prod"]
    if step >= 4:   # DAC ODA: no zero-fill
        d["dac_oda_log"] = d["dac_oda_log"].where(d["dac_oda_received"].notna())
    if step >= 5:   # DSA + S&P from new tables, carry-forward, not-assessed/unrated dummies (rows kept)
        d = d.merge(cf[["iso3", "year", "dsa", "sp"]].rename(
            columns={"iso3": "_i", "year": "_y", "dsa": "dsa_new", "sp": "sp_new"}),
            left_on=k["left_on"], right_on=["_i", "_y"], how="left").drop(columns=["_i", "_y"])
        d["sp_rating_num"] = d["sp_new"].map(rs.SP_MAP).fillna(0)     # + sp_unrated dummy
        d["sp_unrated"] = d["sp_new"].isna().astype(int)
        d["dsa_not_assessed"] = d["dsa_new"].isna().astype(int)
    return d, ctrls


def n_reg(d, ctrls):
    return len(rs.model_sample(d, "prep", ctrls))


rows, null_rows = [], []


def record(label, d, ctrls, note=""):
    k = n_reg(d, ctrls)
    rows.append({"change (cumulative)": label, "projects_in_regression": k,
                 "vs_R_today": k - rows[0]["projects_in_regression"] if rows else 0, "note": note})


reg0 = rs.build_reg_df(raw0)
d, c = apply_controls(reg0, 0); record("0. R today (regression5)", d, c)
record("1. DSA spelling fix (L443)", d, c, "no row change; 388 distress projects re-coded")
for step, label, note in [(2, "2. V-Dem v2x_polyarchy for polity2", ""),
                          (3, "3. WDI oil/gas rents, no zero-fill", "replaces invented zeros"),
                          (4, "4. DAC ODA, no zero-fill", "honest nulls cost rows"),
                          (5, "5. DSA + S&P: new data, carry-forward, unrated/not-assessed dummies", "rows kept")]:
    d, c = apply_controls(reg0, step); record(label, d, c, note)

raw6, n6 = fill_pid(raw0, PID_PLAIN)
d6, c = apply_controls(rs.build_reg_df(raw6), 5)
record("6. PID dates from new documents file (plain PID)", d6, c, f"{n6} null PID dates filled")
raw7, n7 = fill_pid(raw0, PID_ANY)
d7, c = apply_controls(rs.build_reg_df(raw7), 5)
record("7. + PID/ISDS and Program Information Documents", d7, c, f"{n7} null PID dates filled")
d8, c = apply_controls(rs.build_reg_df(raw7, env="combined"), 5)
record("8. ESF risk rating where env category missing", d8, c, "user ranking: H=3, S=3, M=2, L=1")

out = pd.DataFrame(rows)
out.to_csv(os.path.join(HERE, "recovery_report.csv"), index=False)
print(out.to_string(index=False))

# ── null cells: R today vs after step 5, in the rows that reach the control stage ──
base0 = reg0[reg0["log_prep_time"].notna() & reg0["env_risk_num"].notna()]
d5, _ = apply_controls(reg0, 5)
base5 = d5[d5["log_prep_time"].notna() & d5["env_risk_num"].notna()]
src = {"polity2": ("polity2", "polity2 -> v2x_polyarchy"),
       "oil": ("oil_prod", "Ross-Mahdavi oil -> WDI oil rent"),
       "gas": ("gas_prod", "Ross-Mahdavi gas -> WDI gas rent"),
       "dsa": ("dsa", "DSA (regression5 -> dsa_credit + carry-forward)"),
       "sp": ("sp_rating", "S&P (regression5 -> dsa_credit + carry-forward)")}
after = {"polity2": base5["polity2"], "oil": base5["log_oil_prod"], "gas": base5["log_gas_prod"],
         "dsa": base5["dsa_new"], "sp": base5["sp_new"]}
for key, (col, label) in src.items():
    before = int(raw0.loc[base0.index, col].isna().sum())
    aft = int(after[key].isna().sum())
    null_rows.append({"variable": label, "null_before": before, "null_after": aft,
                      "recovered": before - aft, "rows_checked": len(base0)})
nulls = pd.DataFrame(null_rows)
nulls.to_csv(os.path.join(HERE, "recovery_nulls.csv"), index=False)
print("\nnull cells in the", len(base0), "projects that reach the control stage:")
print(nulls.to_string(index=False))
