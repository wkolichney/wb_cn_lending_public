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
OUT_DIR = f"{ROOT_PATH}workbench/dac_oda/pipeline/_out/"

######## dataset specific ########
# OECD DAC2A, SDMX. key = DONOR . RECIPIENT . MEASURE . UNIT_MEASURE . PRICE_BASE
#   ALLD = "Official donors" total (ONE donor row, no summing, no aggregate double count)
#   206  = ODA disbursements (net: repayments make some values negative)
#   V    = current prices (Q = constant). Current, so the export can divide by current-US$ GDP.
DAC_URL = "https://sdmx.oecd.org/public/rest/data/OECD.DCD.FSD,DSD_DAC2@DF_DAC2A,/ALLD..206.USD.V"
DAC_PARAMS = {"startPeriod": "2000", "format": "csvfilewithlabels"}
RAW_SNAPSHOT = f"{ROOT_PATH}dataset/import/api/_cache/dac_oda_raw.csv"
FRESH_PULL = False

EXPECTED = {"DONOR": "ALLD", "MEASURE": 206, "UNIT_MEASURE": "USD", "PRICE_BASE": "V", "UNIT_MULT": 6}

# DAC recipient codes that aren't ISO3 for a borrower (checked 12/19/2026)
ISO3_RECODE = {"XKV": "XKX"}

YEAR_MIN, YEAR_MAX = 2000, 2025
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

######## SQL ########
RENAME = {"TIME_PERIOD": "year", "OBS_VALUE": "oda_disb_usd_mn"}
SQL_COL = {"dac_oda": ["iso3", "year", "oda_disb_usd_mn"]}
PK = {"dac_oda": ["iso3", "year"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
