import os
from dotenv import load_dotenv
load_dotenv()

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "real"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"

WB_PROJ_OP_URL = "https://search.worldbank.org/api/v3/projects/all.xlsx"
WB_PROJ_LOCAL = f"{ROOT_PATH}dataset/import/api/wb_project.xlsx"
# swap depending on if want fresh pull from internet (WB_PROJ_OP_URL) or the machine's copy (WB_PROJ_LOCAL).
# Should be the same pull the project table was loaded from (new projects in a fresher
# pull would fail the project_id foreign key). main.py warns if the as-of dates differ.
WB_PATH = WB_PROJ_OP_URL

######## dataset specific ########
# cell A1 of the Sectors sheet looks like: 'World Bank Projects, data as of 11/26/2026 14:02:38 EST'
WB_AS_OF_PATTERN = r"data as of (\d{1,2}/\d{1,2}/\d{4})"

WB_SECTOR_OPTION = {
    'sheet_name': "Sectors",
    'skiprows': 1
}

# raw WB column -> SQL column. Read-in check fails if the raw columns change.
WB_SECTOR_RENAME = {
    'Project ID': 'project_id',
    'Major Sector': 'major_sector_name',
    'Sector': 'sub_sector',
    'Sector Percent': 'sector_percent',
}

# where approval year comes from
PROJECT_TABLE = {
    'table': 'project',
    'project_id_col': 'project_id',
    'date_col': 'boardapprovaldate',
}

######## taxonomy cutover ########
# Rows with approval year >= this get 2025-taxonomy names; earlier rows (and rows with
# no approval date) keep FY17 names. From eda.ipynb: Digital Development and Energy and
# Mineral Resources first appear in 2024; Social Protection is unused 2006-2023 and returns in 2024.
TAXONOMY_2025_FIRST_YEAR = 2024

######## major sector harmonization ########
# Which dict applies to a project depends on its year (TAXONOMY_2025_FIRST_YEAR).

# FY17 taxonomy (Revised July 1, 2016): FY17-prefixed, (Historic), and older names -> FY17 major sectors
# ['', ''] = set to NULL on purpose; those rows are not inserted.
RENAME_MAJOR_SECTOR_FY17_DICT = {
    'FY17 - Agriculture, Fishing and Forestry' : ['AX','Agriculture, Fishing and Forestry'], # FY17 (2016 taxonomy) has no oxford comma
    'FY17 - Public Administration' : ['BX', 'Public Administration'],
    'FY17 - Social Protection' : ['SX', 'Social Protection'],
    'Transportation' : ['TX', 'Transportation'],
    'FY17 - Water, Sanitation and Waste Management' : ['WX', 'Water, Sanitation and Waste Management'],
    'FY17 - Information and Communications Technologies' : ['CX', 'Information and Communications Technologies'],
    'Agriculture, Fishing and Forestry' : ['AX', 'Agriculture, Fishing and Forestry'],
    'Information and Communications Technologies' : ['CX', 'Information and Communications Technologies'],
    'Financial Sector' : ['FX', 'Financial Sector'],
    'Energy and Extractives' : ['LX', 'Energy and Extractives'],
    'FY17 - Education' : ['EX', 'Education'],
    'FY17 - Transportation' : ['TX', 'Transportation'],
    'Water, Sanitation and Waste Management' : ['WX', 'Water, Sanitation and Waste Management'],
    'FY17 - Industry, Trade and Services' : ['YX', 'Industry, Trade and Services'],
    'Public Administration' : ['BX', 'Public Administration'],
    'FY17 - Financial Sector' : ['FX', 'Financial Sector'],
    'FY17 - Health' : ['HX', 'Health'],
    'Education' : ['EX', 'Education'],
    '(Historic)Electric Power & Other Energy' : ['LX', 'Energy and Extractives'], # just energy and extractives, because the sub sectors under this are other types (hyrdo...)
    '(Historic)Oil & Gas' : ['LX', 'Energy and Extractives'], # but make the sub sectors for this Oil and Gas
    '(Historic)Health and other social services' : ['HX', 'Health'], #bunch social service sector stuff thrown in here tho under sector level 2
    'Industry, Trade and Services' : ['YX', 'Industry, Trade and Services'],
    '(Historic)Multisector' : ['', ''], #look back on, maybe null for now
    'FY17 - Energy and Extractives' : ['LX', 'Energy and Extractives'],
    '(Historic)Mining' : ['LX', 'Energy and Extractives'],
    'Health' : ['HX', 'Health'],
    '(Historic)Industry' : ['YX', 'Industry, Trade and Services'],
    '(Historic)Tourism' : ['YX', 'Industry, Trade and Services'], # sector level 2 can be Tourism tho
    '(Historic)Economic Policy' : ['YX', 'Industry, Trade and Services'], # but maybe sector level 2 would be Public Administration - Industry, Trade and Services
    '(Historic)Environment' : ['WX', 'Water, Sanitation and Waste Management'], # ??? sometimes waste management, sometimes (Historic)Environmental institutions, or (Historic)Natural resources management
    'Social Protection' : ['SX', 'Social Protection'],
    '(Historic)Sector not applicable' : ['', ''], #leave NA on purpose
    '(Historic)Private Sector Development' : ['YX', 'Industry, Trade and Services'], #cuz some of the sector2 where things like "business environment" or privatization, fitting new sector level 2 for this major sector
}

# 2025 taxonomy (June 2025): 2025-only names, names shared with FY17, and FY17 names with a
# 2025 successor -> 2025 major sectors
RENAME_MAJOR_SECTOR_2025_DICT = {
    # FY17 names with a 2025 successor. No explicit crosswalk in docs/source_material/world_bank_sector_taxonomy_june_2025.txt;
    # LX -> LLX follows the doubled-letter pattern of every other major, and LLZ is defined as
    # "Energy and extractives activities..." (line 2560). No CCX exists in 2025; DDE covers
    # "information and communication technology (ICT) infrastructure..." (lines 897-899).
    'Energy and Extractives' : ['LLX', 'Energy and Mineral Resources'],
    'Information and Communications Technologies' : ['DDX', 'Digital Development'],
    # names shared with FY17, and 2025-only names
    'Agriculture, Fishing and Forestry' : ['AAX', 'Agriculture, Fishing, and Forestry'], # wb sector 2025 doc uses oxford comma
    'Public Administration' : ['BBX', 'Public Administration'],
    'Digital Development' : ['DDX', 'Digital Development'],
    'Education' : ['EEX', 'Education'],
    'Financial Sector' : ['FFX', 'Financial Sector'],
    'Health' : ['HHX', 'Health'],
    'Energy and Mineral Resources' : ['LLX', 'Energy and Mineral Resources'],
    'Social Sustainability and Inclusion' : ['NNX', 'Social Sustainability and Inclusion'], #social support?
    'Social Protection' : ['SSX', 'Social Protection'],
    'Transportation' : ['TTX', 'Transportation'],
    'Water, Sanitation and Waste Management' : ['WWX', 'Water, Sanitation, and Waste Management'],
    'Industry, Trade and Services' : ['YYX', 'Industry, Trade, and Services'],
}

# (Historic)Urban Development has no FY17 home; its rows move by sub sector to an FY17 major
# (code from RENAME_MAJOR_SECTOR_FY17_DICT). Reasoning: docs\decision\urbandevelopment_fy17_classification.md
URBAN_MAJOR_RAW = '(Historic)Urban Development'
URBAN_DEVELOPMENT_SUBSECTOR_REMAP = {
    'YX': ['(Historic)Urban housing'],
    'BX': ['(Historic)Urban management', '(Historic)Other urban development', '(Historic)Urban development adjustment'],
    'WX': ['(Historic)Urban environment']
}

######## major_sector lookup ########
# https://documents1.worldbank.org/curated/en/717171468330968494/txt/653640BR0CODE20Official0Use0Only090.txt
# https://www.worldbank.org/ext/en/development-topics
# https://ppi.worldbank.org/content/dam/PPI/documents/PPI-2024-Annual-Report-Interactive.pdf
# Every row goes into major_sector, used or not.
MAJOR_SECTOR_IS_INFRA = {
    # FY17 names
    'Agriculture, Fishing and Forestry':            0,
    'Public Administration':                        0,
    'Social Protection':                            0,
    'Transportation':                               1,
    'Water, Sanitation and Waste Management':       1,
    'Information and Communications Technologies':  1,
    'Financial Sector':                             0,
    'Energy and Extractives':                       1,
    'Education':                                    0,
    'Industry, Trade and Services':                 0,
    'Health':                                       0,
    # 2025-only names
    'Agriculture, Fishing, and Forestry':           0,
    'Social Sustainability and Inclusion':          0,
    'Industry, Trade, and Services':                0,
    'Energy and Mineral Resources':                 1,
    'Water, Sanitation, and Waste Management':      1,
    'Digital Development':                          1,
}

######## SQL columns, per table, in insert order (parent -> child) ########
SQL_COL = {
    'major_sector': ['major_sector_name', 'is_infra'],
    'project_sector': ['project_id', 'major_sector_name', 'sub_sector', 'sector_percent'],
}

######## load_log ########
LOAD_LOG_SOURCE = 'wb_project_sector'
LOAD_LOG_PROJECT_SOURCE = 'wb_project'   # the project load; its as_of_date should match ours

######## SQL SPECIFIC ########
INSERT_OPTION = {
    "if_exists": 'append',
    'index': False,
    'chunksize': 5000,
}
