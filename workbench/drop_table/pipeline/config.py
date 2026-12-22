"""Drop table, import view: which projects a NULL would drop, judged on the MySQL tables as loaded.

Rule: a NULL in any variable the regression needs drops the project (fixest list-wise deletion).
No R handling (fills, BoP trade fallback, WGI 2001 mean, PAD-for-PID, grantamt) is applied here.
Read-only: the engine is put in READ ONLY mode and only SELECTs are run.
"""
import os
from dotenv import load_dotenv
load_dotenv()

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "real"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## paths ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
INSERT_DIR = f"{ROOT_PATH}database/insert_sql/"          # loaders: their config/function are imported, never run
WB_PROJ_LOCAL = f"{ROOT_PATH}dataset/import/api/wb_project.xlsx"   # for names of no-iso3 projects + sector rows
OUT_PATH = f"{ROOT_PATH}workbench/drop_table/output/drop_table_import.xlsx"

######## scope ########
YEAR_MIN, YEAR_MAX = 2000, 2021          # approval-year window (R reg_df filter)
REGIONAL_FROM_LOADER = "wb_indicator"    # NOT_A_COUNTRY of this loader = regional aggregates (checked equal across loaders)

# PID = concept-stage document; same three types as the old export (main_regression_export.py L15-18)
######## amount columns (DECISION 2026-12-21: for now, the import check uses these) ########
# curr_total_commitment = ibrd + ida + grant (checked, 99%); the old totalamt was ibrd + ida only.
# Matching this to the export code is a separate step.
TOTALAMT_COL = "curr_total_commitment"
LENDPROJECTCOST_COL = "curr_project_cost"

PID_TYPES = [
    'Project Information Document',
    'Project Information and Integrated Safeguards Data Sheet',
    'Program Information Document',
]

######## variables ########
# kind "project": one value per project (SQL returns project_id, value)
# kind "cy": country-year, joined at (iso3, approval year) (SQL returns iso3, year, value)
# loader: database/insert_sql/<loader>, whose config gives the drop rules (NOT_A_COUNTRY, YEAR_MIN/MAX, EXCLUDE_HOST)
# raw: which raw snapshot cross-check to run (None = rules only)
# models: outcome models that need it ("all" = every model)
def _wdi(var, code, models="all"):
    return {"var": var, "kind": "cy", "loader": "wb_indicator", "raw": ("wb_indicator", code), "models": models,
            "source": f"wb_indicator_value {code}",
            "sql": "SELECT iso3, `year`, `value` FROM wb_indicator_value "
                   f"WHERE indicator_code = '{code}'"}

VARS = [
    # ---- project level ----
    {"var": "pid_first_date", "kind": "project", "models": ["prep"], "source": "document (PID types), min doc_date",
     "sql": None},  # built in function.read_pid_date (needs PID_TYPES)
    {"var": "closingdate", "kind": "project", "models": ["impl"], "source": "project.closingdate",
     "sql": "SELECT project_id, closingdate AS value FROM project"},
    {"var": "totalamt", "kind": "project", "models": "all",
     "source": f"project.{TOTALAMT_COL} (includes grants; old totalamt did not)",
     "sql": f"SELECT project_id, {TOTALAMT_COL} AS value FROM project"},
    {"var": "lendprojectcost", "kind": "project", "models": "all",
     "source": f"project.{LENDPROJECTCOST_COL}",
     "sql": f"SELECT project_id, {LENDPROJECTCOST_COL} AS value FROM project"},
    {"var": "is_infra", "kind": "project", "models": "all",
     "source": "project_sector -> major_sector.is_infra, main (largest %) sector",
     "sql": "SELECT ps.project_id, ms.is_infra AS value, ps.sector_percent FROM project_sector ps "
            "JOIN major_sector ms USING (major_sector_name)"},
    {"var": "env_category", "kind": "project", "models": ["env"], "source": "project.envassesmentcategorycode",
     "sql": "SELECT project_id, envassesmentcategorycode AS value FROM project"},
    # ---- country-year ----
    _wdi("log_pop", "SP.POP.TOTL"),
    _wdi("gdp_growth", "NY.GDP.MKTP.KD.ZG"),
    _wdi("resource_rents", "NY.GDP.TOTL.RT.ZS"),
    _wdi("fdi_pct_gdp", "BX.KLT.DINV.WD.GD.ZS"),
    _wdi("ext_debt_gni", "DT.DOD.DECT.GN.ZS"),
    _wdi("inflation", "FP.CPI.TOTL.ZG"),
    _wdi("trade_pct_gdp", "NE.TRD.GNFS.ZS"),
    _wdi("wgi_ge", "GOV_WGI_GE.EST"),
    _wdi("wgi_pv", "GOV_WGI_PV.EST"),
    {"var": "dac_oda", "kind": "cy", "loader": "dac_oda", "raw": ("dac_oda", None), "models": "all",
     "source": "dac_oda.oda_disb_usd_mn",
     "sql": "SELECT iso3, `year`, oda_disb_usd_mn AS value FROM dac_oda"},
    {"var": "ideal_pt_chn", "kind": "cy", "loader": "un_voting", "raw": None, "models": "all",
     "source": "un_voting.ideal_point_distance, counterpart CHN",
     "sql": "SELECT iso3, `year`, ideal_point_distance AS value FROM un_voting WHERE counterpart = 'CHN'"},
    {"var": "ideal_pt_usa", "kind": "cy", "loader": "un_voting", "raw": None, "models": "all",
     "source": "un_voting.ideal_point_distance, counterpart USA",
     "sql": "SELECT iso3, `year`, ideal_point_distance AS value FROM un_voting WHERE counterpart = 'USA'"},
    # china_exp_pct = exports to China / GDP (current US$): both parts must exist
    {"var": "china_exp_pct:exports", "kind": "cy", "loader": "trade_china", "raw": ("trade_china", None),
     "models": "all", "source": "trade_china.exports_to_china_usd",
     "sql": "SELECT iso3, `year`, exports_to_china_usd AS value FROM trade_china"},
    _wdi("china_exp_pct:gdp_usd", "NY.GDP.MKTP.CD"),
    {"var": "china_fdi", "kind": "cy", "loader": "china_fdi", "raw": ("china_fdi", None), "models": "all",
     "source": "china_fdi.fdi_stock_chn_hkg_mac_usd",
     "sql": "SELECT iso3, `year`, fdi_stock_chn_hkg_mac_usd AS value FROM china_fdi"},
    {"var": "dsa", "kind": "cy", "loader": "dsa_credit", "raw": None, "models": "all",
     "source": "dsa_credit.dsa",
     "sql": "SELECT iso3, `year`, dsa AS value FROM dsa_credit"},
    {"var": "sp_rating", "kind": "cy", "loader": "dsa_credit", "raw": None, "models": "all",
     "source": "dsa_credit.rating_id -> credit_lookup.s_p",
     "sql": "SELECT d.iso3, d.`year`, c.s_p AS value FROM dsa_credit d "
            "LEFT JOIN credit_lookup c USING (rating_id)"},
    {"var": "v2x_pubcorr", "kind": "cy", "loader": "vdem", "raw": None, "models": "all",
     "source": "vdem.v2x_pubcorr",
     "sql": "SELECT iso3, `year`, v2x_pubcorr AS value FROM vdem"},
    {"var": "v2x_polyarchy", "kind": "cy", "loader": "vdem", "raw": None, "models": "all",
     "source": "vdem.v2x_polyarchy (loaded; polity2 is not)",
     "sql": "SELECT iso3, `year`, v2x_polyarchy AS value FROM vdem"},
]

# outcome models: the waterfalls. Every model also needs the "all" vars.
MODELS = ["prep", "impl", "env"]

# R inputs with no MySQL source: listed, never counted as drops
NOT_IN_DB = [
    {"var": "log_gdp", "needs": "NY.GDP.MKTP.KD (constant US$)", "why": "not in wb_indicator config; only MKTP.CD and PCAP.KD loaded"},
    {"var": "log_oil_prod / log_gas_prod", "needs": "oil/gas production volumes", "why": "no loader; only rents (PETR/NGAS .RT.ZS) loaded"},
    {"var": "polity2", "needs": "Polity5", "why": "democracy table exists but has 0 rows; vdem.v2x_polyarchy is the loaded measure"},
    {"var": "infra_lag1 / infra_lag3", "needs": "AidData CLG-LMIC", "why": "treatment is read from the xlsx in R, not MySQL"},
]
NEVER_NULL_NOTE = [
    {"var": "num_conflicts / war / intrastate / conflict_active",
     "why": "ucdp_conflict lists conflicts only: no row = no conflict, so there is no NULL to drop on"},
]

# how the WB project file names a project's country (for the no-iso3 list)
WB_PROJECT_OPTION = {'sheet_name': "World Bank Projects", 'skiprows': 2, 'usecols': ['id', 'countryshortname']}
