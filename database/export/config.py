import os
from dotenv import load_dotenv
load_dotenv()

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "real"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
OUT_DIR = f"{ROOT_PATH}dataset/export/"
# file name gets the run's date in front: 2026-12-21-project_document_regression.xlsx
# a second run on the same day stops instead of overwriting (delete the old file on purpose, or use --out)
OUT_NAME = "project_document_regression.xlsx"
OUT_STAMP = "%Y-%m-%d"

# sheet name -> what goes in it (built in main.py); R reads these names
SHEETS = ["project", "ctrl_cy", "steel"]


######## project grain ########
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
FROM project AS p;
"""


######## project x sector grain ########
# sub-sectors summed to major sector; rank 1 = largest share, name breaks ties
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
        ORDER BY major_sector_percent DESC, major_sector_name
    ) AS sector_rank
FROM sector_major;
"""
# SQL column -> short name in sector_{rank}_{short}
SECTOR_FIELD = {'major_sector_name': 'name', 'major_sector_percent': 'pct', 'is_infra': 'is_infra'}


######## project x document type grain ########
# full WB doc_type -> short name used in column names ({short}_{first|last}_{field})
DOC_SHORT = {
    'Project Information Document': 'pid',
    'Project Information and Integrated Safeguards Data Sheet': 'pid_isds',
    'Program Information Document': 'prog_id',
    'Project Appraisal Document': 'pad',
    'Procurement Plan': 'pp',
    'Implementation Status and Results Report': 'isr',
    'Implementation Completion and Results Report': 'icr',
}
# the start-document types; pid_any_* = earliest/latest among these
PID_TYPES = [
    'Project Information Document',
    'Project Information and Integrated Safeguards Data Sheet',
    'Program Information Document',
]
DOC_FIELD = {'doc_id': 'id', 'doc_name': 'name', 'doc_date': 'date'}

# first and last dated document per (project, doc_type); undated docs can't rank, so they're left out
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
    WHERE d.doc_type IN :doc_types
      AND d.doc_date IS NOT NULL
)
SELECT *
FROM docs
WHERE rn_first = 1 OR rn_last = 1
ORDER BY project_id, doc_type, doc_date;
"""


######## country-year grain ########
WB_SQL = "SELECT iso3, year, indicator_code, value FROM wb_indicator_value;"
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

UN_SQL = "SELECT * FROM un_voting;"
UN_FIELD = {'agree': 'agree', 'ideal_point_distance': 'ideal_pt'}   # -> agree_chn, ideal_pt_usa, ...

# already one row per (iso3, year) in SQL; merged in this order (column order of ctrl_cy)
CY_SQL = {
    'trade': "SELECT * FROM trade_china;",
    'fdi':   "SELECT * FROM china_fdi;",
    'oda':   "SELECT * FROM dac_oda;",
    'dsa': """
        SELECT dc.iso3, dc.year, dc.dsa, cl.s_p, cl.moody, cl.fitch
        FROM dsa_credit AS dc
        LEFT JOIN credit_lookup AS cl
            ON dc.rating_id = cl.rating_id;
    """,
    'vdem':  "SELECT * FROM vdem;",
    'ucdp': """
        SELECT
            iso3, year,
            COUNT(*) AS num_conflicts,
            MAX(CASE WHEN intensity_level = 2 THEN 1 ELSE 0 END) AS war,
            MAX(CASE WHEN type_of_conflict IN (3, 4) THEN 1 ELSE 0 END) AS intrastate_conflict
        FROM ucdp_conflict
        GROUP BY iso3, year;
    """,
}
CY_KEY = ['iso3', 'year']


######## year grain ########
STEEL_SQL = "SELECT year, china_steel_mt, world_steel_mt FROM china_steel;"


######## frozen file to compare against (main.py --compare) ########
FROZEN_PATH = f"{OUT_DIR}2026-12-21-0624-project_document_regression.xlsx"
