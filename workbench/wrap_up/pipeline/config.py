"""Regression export (deliverable 1): settings and SQL.

Built from workbench/wrap_up/after/main_regression_export.ipynb (draft) and
workbench/wrap_up/after/config.py (draft). Decisions: docs/decision/variable.md.
Layer rule: SQL = grain, Python = pivot/merge/checks. No row drops, date filters or fills here.
"""
import os
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "real"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## paths ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
OUT_DIR = f"{ROOT_PATH}dataset/export/"                  # main.py takes an optional out dir instead
# run timestamp, local time, 24h (no ':' allowed in Windows file names) -> 2026-12-21-1430-project_document_regression.xlsx
OUT_NAME = f"{datetime.now():%Y-%m-%d-%H%M}-project_document_regression.xlsx"

# Cell-for-cell reference: the notebook's output (regression6, written 2026-12-21 05:55).
# None = skip the comparison (e.g. after a planned data change).
REF_PATH = f"{ROOT_PATH}dataset/export/2026-12-21-project_document_regression.xlsx"

# how R reads the file; read-back and reference checks use the same options
READ_BACK_OPTION = {"sheet_name": None, "keep_default_na": False, "na_values": [""]}

######## documents ########
PID_TYPES = [
    'Project Information Document',
    'Project Information and Integrated Safeguards Data Sheet',
    'Program Information Document',
]

DOC_SHORT = {
    'Project Information Document': 'pid',
    'Project Information and Integrated Safeguards Data Sheet': 'pid_isds',
    'Program Information Document': 'prog_id',
    'Project Appraisal Document': 'pad',
    'Procurement Plan': 'pp',
    'Implementation Status and Results Report': 'isr',
    'Implementation Completion and Results Report': 'icr',
}
DOC_TYPE = list(DOC_SHORT)                                # the 7 types pulled from SQL
DOC_FIELD = {'doc_id': 'id', 'doc_name': 'name', 'doc_date': 'date'}   # -> pad_first_date

######## sectors ########
SECTOR_FIELD = {'major_sector_name': 'name', 'major_sector_percent': 'pct', 'is_infra': 'is_infra'}

######## country-year ########
CY_KEY = ['iso3', 'year']

WB_SHORT = {
    'SP.POP.TOTL':          'pop',
    'NY.GDP.MKTP.CD':       'gdp_usd',             # current US$
    'NY.GDP.PCAP.KD':       'gdp_pc_const',        # per capita, constant 2015 US$
    'NY.GDP.MKTP.KD.ZG':    'gdp_growth',
    'NY.GDP.TOTL.RT.ZS':    'resource_rents',
    'NY.GDP.PETR.RT.ZS':    'oil_rents',
    'NY.GDP.NGAS.RT.ZS':    'gas_rents',
    'BX.KLT.DINV.WD.GD.ZS': 'fdi_pct_gdp',
    'DT.DOD.DECT.GN.ZS':    'ext_debt_gni',
    'NE.TRD.GNFS.ZS':       'trade_pct_gdp',
    'BX.GSR.GNFS.CD':       'bop_exports_usd',     # trade fallback
    'BM.GSR.GNFS.CD':       'bop_imports_usd',     # trade fallback
    'FP.CPI.TOTL.ZG':       'inflation',
    'NY.GDP.DEFL.KD.ZG':    'inflation_deflator',  # CPI fallback
    'GOV_WGI_GE.EST':       'wgi_ge',
    'GOV_WGI_PV.EST':       'wgi_pv',
}

UN_FIELD = {'agree': 'agree', 'ideal_point_distance': 'ideal_pt'}   # -> ideal_pt_chn

######## SQL (each query returns its table's natural grain) ########
PROJECT_SQL = """
SELECT
    p.project_id,
    p.project_name,
    p.iso3,
    p.status,
    p.boardapprovaldate,
    p.loan_effective_date,
    p.closingdate,
    p.curr_project_cost,
    p.curr_ibrd_commitment,
    p.idacommamt,
    p.grantamt,
    p.curr_total_commitment,
    p.lendinginstr,
    p.envassesmentcategorycode,
    p.esrc_ovrl_risk_rate,
    p.projectfinancialtype
FROM project AS p
"""

# grain: project x major sector
SECTOR_SQL = """
WITH sector_major AS (
    SELECT
        ps.project_id,
        ps.major_sector_name,
        ms.is_infra,
        SUM(ps.sector_percent) AS major_sector_percent
    FROM project_sector AS ps
    JOIN major_sector AS ms
        ON ms.major_sector_name = ps.major_sector_name
    GROUP BY ps.project_id, ps.major_sector_name, ms.is_infra
)
SELECT
    *,
    ROW_NUMBER() OVER (
        PARTITION BY project_id
        ORDER BY major_sector_percent DESC, major_sector_name   -- name = tiebreaker
    ) AS sector_rank
FROM sector_major
"""

# grain: project x doc_type x {first, last}; :doc_type is bound to DOC_TYPE
# doc_date IS NOT NULL: a NULL date must not win the first/last ranking over an observed one
DOCS_SQL = """
WITH docs AS (
    SELECT
        d.doc_id,
        d.doc_name,
        d.doc_type,
        d.doc_date,
        pd.project_id,
        ROW_NUMBER() OVER (
            PARTITION BY pd.project_id, d.doc_type
            ORDER BY d.doc_date ASC, d.doc_id ASC
        ) AS rn_first,
        ROW_NUMBER() OVER (
            PARTITION BY pd.project_id, d.doc_type
            ORDER BY d.doc_date DESC, d.doc_id DESC
        ) AS rn_last
    FROM document AS d
    JOIN project_document AS pd
        ON pd.doc_id = d.doc_id
    WHERE d.doc_type IN :doc_type
      AND d.doc_date IS NOT NULL
)
SELECT *
FROM docs
WHERE rn_first = 1 OR rn_last = 1
ORDER BY project_id, doc_type, doc_date
"""

# grain: iso3 x year x indicator_code
WB_SQL = "SELECT iso3, year, indicator_code, value FROM wb_indicator_value"

# grain: iso3 x year x counterpart
UN_SQL = "SELECT * FROM un_voting"

# grain: iso3 x year, merged as-is (order = column order in the output)
CY_SQL = {
    'trade': "SELECT * FROM trade_china",
    'fdi':   "SELECT * FROM china_fdi",
    'oda':   "SELECT * FROM dac_oda",
    'dsa': """
        SELECT dc.iso3, dc.year, dc.dsa, cl.s_p, cl.moody, cl.fitch
        FROM dsa_credit AS dc
        LEFT JOIN credit_lookup AS cl
            ON dc.rating_id = cl.rating_id
    """,
    'vdem':  "SELECT * FROM vdem",
    # collapse conflict rows to iso3 x year; "no row = 0" is R's job
    'ucdp': """
        SELECT
            iso3, year,
            COUNT(*) AS num_conflicts,
            MAX(CASE WHEN intensity_level = 2 THEN 1 ELSE 0 END) AS war,
            MAX(CASE WHEN type_of_conflict IN (3,4) THEN 1 ELSE 0 END) AS intrastate_conflict
        FROM ucdp_conflict
        GROUP BY iso3, year
    """,
}

# grain: year (no iso3)
STEEL_SQL = "SELECT year, china_steel_mt, world_steel_mt FROM china_steel"

######## info only: coverage window printed at the end (no filter applied) ########
YEAR_MIN, YEAR_MAX = 2000, 2021
