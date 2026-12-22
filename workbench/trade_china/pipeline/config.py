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
OUT_DIR = f"{ROOT_PATH}workbench/trade_china/pipeline/_out/"

######## dataset specific ########
# IMF International Merchandise Trade Statistics, SDMX 2.1, CSV.
# key = COUNTRY . INDICATOR . COUNTERPART_COUNTRY . FREQUENCY ; empty COUNTRY = all reporters
IMTS_URL = ("https://api.imf.org/external/sdmx/2.1/data/IMF.STA,IMTS/"
            ".XG_FOB_USD+MG_CIF_USD.CHN+HKG+MAC.A")
IMTS_HEADERS = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
RAW_SNAPSHOT = f"{ROOT_PATH}dataset/import/api/_cache/trade_china_raw.csv"
FRESH_PULL = False

RAW_COL = ["COUNTRY", "INDICATOR", "COUNTERPART_COUNTRY", "TIME_PERIOD", "OBS_VALUE"]
INDICATOR_COL = {"XG_FOB_USD": "exports_to_china_usd",     # goods exports, FOB, reported by the country
                 "MG_CIF_USD": "imports_from_china_usd"}   # goods imports, CIF, reported by the country
# DECISION: "China" = Mainland + Hong Kong + Macao (Taiwan excluded). HK carries re-exports.
CHINA = ["CHN", "HKG", "MAC"]

# IMF codes that aren't ISO3 for a borrower (checked 12/19/2026)
ISO3_RECODE = {"KOS": "XKX", "WBG": "PSE", "SCG": "SRB"}  # SCG = Serbia and Montenegro (DECISION)

# OBS_VALUE is in US dollars (SCALE=6 is a display hint, not a multiplier).
# Sanity check on a known value: US imports from China 2019 ~ $450-470 bn.
UNIT_CHECK = {"COUNTRY": "USA", "INDICATOR": "MG_CIF_USD", "COUNTERPART_COUNTRY": "CHN",
              "TIME_PERIOD": 2019, "range": (3e11, 6e11)}

YEAR_MIN, YEAR_MAX = 2000, 2025
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

######## SQL ########
SQL_COL = {"trade_china": ["iso3", "year", "exports_to_china_usd", "imports_from_china_usd"]}
PK = {"trade_china": ["iso3", "year"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
