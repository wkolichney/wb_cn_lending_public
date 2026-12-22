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
OUT_DIR = f"{ROOT_PATH}workbench/dsa_credit/pipeline/_out/"   # gitignored: holds commercial ratings

######## dataset specific ########
# IMF Debt Sustainability Analysis risk ratings (public), via the Debt Justice data portal export
DSA_PATH = f"{ROOT_PATH}dataset/import/manual/debt_data_portal_datasets.xls"
DSA_SHEET = "IMF risk analysis of countries"
DSA_VALUES = ["Low", "Moderate", "High", "In debt distress"]

# Sovereign credit ratings: COMMERCIAL (Economist Intelligence Unit, via Tianyi). Never commit,
# never share. Dyadic origin x destination x year; the rating belongs to the destination.
RATING_PATH = f"{ROOT_PATH}dataset/import/manual/ratings.xlsx"
RATING_SHEET = "Hoja1"
RATING_COL = ["iso3_d", "year", "rating"]
# the 1-22 lookup sits in columns H-K of the same sheet (header in the first row)
LOOKUP_COL = {"Unnamed: 7": "rating_id", "Unnamed: 8": "s_p", "Unnamed: 9": "moody", "Unnamed: 10": "fitch"}
LOOKUP_HEADER = ["S&P", "Moody's", "Fitch"]

YEAR_MIN, YEAR_MAX = 2000, 2025
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

# DSA country names with no borrower match, dropped on purpose (checked 12/19/2026)
DSA_EXPECTED_UNMATCHED = {"Canada", "Germany", "Kuwait", "Qatar", "Saudi Arabia", "Sweden",
                          "Switzerland", "United Arab Emirates", "United Kingdom", "United States"}

######## SQL ########
SQL_COL = {"credit_lookup": ["rating_id", "s_p", "moody", "fitch"],
           "dsa_credit": ["iso3", "year", "dsa", "rating_id"]}
PK = {"credit_lookup": ["rating_id"], "dsa_credit": ["iso3", "year"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
