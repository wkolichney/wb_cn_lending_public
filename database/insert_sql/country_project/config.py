import os
from dotenv import load_dotenv
load_dotenv()

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "real"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
C_ALT_PATH = f"{ROOT_PATH}dataset/import/manual/country_alternate.csv"

######## dataset specific ########
C_ALT_OPTION = {
    "keep_default_na": False,
    "na_values": [""]
}

WB_PROJ_OP_URL = "https://search.worldbank.org/api/v3/projects/all.xlsx"
WB_PROJ_LOCAL = f"{ROOT_PATH}dataset/import/api/wb_project.xlsx"
WB_PATH = WB_PROJ_OP_URL  # swap swap depending on if want fresh pull from internet or machines

# cell A1 looks of URL looks like: 'World Bank Projects, data as of 11/26/2026 14:00:37 EST'
WB_AS_OF_PATTERN = r"data as of (\d{1,2}/\d{1,2}/\d{4})"

WB_PROJECT_OPTION = {
    'sheet_name' : "World Bank Projects",
    'skiprows': 2
    }

# raw WB columns as of 12/3/2026; read-in check fails if any go missing
WB_EXPECTED_COL = [
    'id', 'regionname', 'countryshortname', 'status', 'last_stage_reached_name',
    'project_name', 'pdo', 'impagency', 'public_disclosure_date', 'boardapprovaldate',
    'loan_effective_date', 'closingdate', 'curr_project_cost', 'curr_ibrd_commitment',
    'idacommamt', 'grantamt', 'curr_total_commitment', 'borrower', 'lendinginstr',
    'envassesmentcategorycode', 'esrc_ovrl_risk_rate', 'supplementprojectflg',
    'cons_serv_reqd_ind', 'proj_last_upd_date', 'projectfinancialtype'
]


# WB placeholder text -> NULL
PROJ_NULL_LIKE = ['Not Available', 'Not Applicable']
PROJ_DATE_COL = [
    'public_disclosure_date', 'boardapprovaldate', 'loan_effective_date',
    'closingdate', 'proj_last_upd_date'
]
PROJ_BOOL_MAP = {'supplementprojectflg': {'Y': True, 'N': False}}
PROJ_CHAR1_COL = ['envassesmentcategorycode', 'esrc_ovrl_risk_rate']


######## SQL columns, per table, in insert order (parent -> child) ########
SQL_COL = {
    'country': ['iso3', 'iso2', 'countryshortname', 'regionname'],
    'country_alternate': ['iso3', 'countryshortname'],
    'project': [
        "project_id", "project_name", "iso3", "status", "last_stage_reached_name",
        "pdo", "impagency", "public_disclosure_date", "boardapprovaldate",
        "loan_effective_date", "closingdate", "curr_project_cost",
        "curr_ibrd_commitment", "idacommamt", "grantamt", "curr_total_commitment",
        "borrower", "lendinginstr", "envassesmentcategorycode", "esrc_ovrl_risk_rate",
        "supplementprojectflg", "cons_serv_reqd_ind", "proj_last_upd_date",
        "projectfinancialtype"
    ],
}

######## Data overrides ########
ISO2_OVERRIDE = {'NAM': 'NA'}               # Namibia's iso2 looks like a null
COUNTRY_NAME_OVERRIDE = {'SOM': 'Somalia'}  # two WB names for Somalia, pick one

######## SQL SPECIFIC ########
INSERT_OPTION = {
    "if_exists": 'append',
    'index': False
}
