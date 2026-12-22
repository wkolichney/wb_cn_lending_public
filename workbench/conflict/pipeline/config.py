import os
from dotenv import load_dotenv
load_dotenv()

######## run mode ########
DRY_RUN = False

######## which database ########
DB_TARGET = "test"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
C_ALT_PATH = f"{ROOT_PATH}dataset/import/manual/country_alternate.csv"
C_ALT_OPTION = {"keep_default_na": False, "na_values": [""]}
OUT_DIR = f"{ROOT_PATH}workbench/conflict/pipeline/_out/"

######## dataset specific ########
# UCDP/PRIO Armed Conflict Dataset v26.1, downloaded 12/19/2026 from
# https://ucdp.uu.se/downloads/ucdpprio/ucdp-prio-acd-261-csv.zip
UCDP_PATH = f"{ROOT_PATH}dataset/import/manual/ucdp/UcdpPrioConflict_v26_1.csv"
UCDP_COL = ["conflict_id", "location", "gwno_loc", "year", "incompatibility",
            "intensity_level", "type_of_conflict"]
# one row per conflict-year; `location` lists every country, comma-separated
LOCATION_SEP = ", "

# UCDP spelling -> the name country_alternate knows. Russia and Yemen were MISSING last time,
# so the export coded Russia 2000-20 and Yemen 2008-21 as "no conflict".
UCDP_NAME_FIX = {
    "Russia (Soviet Union)": "Russia",
    "Yemen (North Yemen)": "Yemen",
    "Cambodia (Kampuchea)": "Cambodia",
    "DR Congo (Zaire)": "Congo, Democratic Republic of",
    "Myanmar (Burma)": "Myanmar",
    "Serbia (Yugoslavia)": "Serbia",
    "Zimbabwe (Rhodesia)": "Zimbabwe",
    "Madagascar (Malagasy)": "Madagascar",
}
# names that may stay unmatched (not borrowers). Anything else unmatched STOPS the pipeline,
# because an unmatched borrower becomes a fake "peace" year in the export.
EXPECTED_UNMATCHED = {"United States of America", "United Kingdom"}

YEAR_MIN, YEAR_MAX = 2000, 2025
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

######## SQL ########
SQL_COL = {"ucdp_conflict": ["conflict_id", "year", "iso3", "incompatibility",
                             "intensity_level", "type_of_conflict"]}
PK = {"ucdp_conflict": ["conflict_id", "year", "iso3"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
