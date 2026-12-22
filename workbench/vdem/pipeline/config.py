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
OUT_DIR = f"{ROOT_PATH}workbench/vdem/pipeline/_out/"

######## dataset specific ########
VDEM_PATH = f"{ROOT_PATH}dataset/import/manual/V-Dem-CY-Core-v16_csv/V-Dem-CY-Core-v16.csv"
VDEM_VERSION = "V-Dem-CY-Core-v16"

# One file, one table. DECISION (coauthors): which democracy index goes in the model.
#   v2x_polyarchy: electoral democracy (what database/create_sql/democracy.sql holds)
#   v2x_libdem:    liberal democracy (what the variables memo names)
#   v2x_pubcorr:   public sector corruption, 0-1, higher = more corrupt
VDEM_COL = ["v2x_polyarchy", "v2x_libdem", "v2x_pubcorr"]
VDEM_ID = {"country_text_id": "iso3", "year": "year"}

YEAR_MIN, YEAR_MAX = 2000, 2025
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

# V-Dem codes with no borrower match, dropped on purpose (checked 12/19/2026):
# PSG Palestine/Gaza (we keep PSE = West Bank), SML Somaliland, ZZB Zanzibar, and non-borrowers.
EXPECTED_UNMATCHED = {"ARE", "CAN", "CHE", "CUB", "DEU", "GBR", "HKG", "KWT", "PRK", "PSG",
                      "QAT", "SAU", "SML", "SWE", "TWN", "USA", "ZZB"}

######## SQL ########
SQL_COL = {"vdem": ["iso3", "year"] + VDEM_COL}
PK = {"vdem": ["iso3", "year"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
