import os
from dotenv import load_dotenv
load_dotenv()

######## run mode ########
# True: build + check, write pipeline/_out/*.csv, no database touched.
DRY_RUN = False

######## which database ########
DB_TARGET = "test"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
OUT_DIR = f"{ROOT_PATH}workbench/china_steel/pipeline/_out/"

######## dataset specific ########
# chinadata.live republishes World Steel Association crude steel output (million tonnes)
STEEL_URL = "https://chinadata.live/api/v2/data/steel-production-china-vs-world"
RAW_SNAPSHOT = f"{ROOT_PATH}dataset/import/api/_cache/china_steel_raw.json"
FRESH_PULL = False

EXPECTED_UNIT = "Million Tonnes"
EXPECTED_COL = ["date", "china", "world_total"]
RENAME = {"date": "year", "china": "china_steel_mt", "world_total": "world_steel_mt"}

# sanity range for China's output, million tonnes (1990: ~66, 2020s: ~1,000)
CHINA_MT_RANGE = (50, 1200)

######## SQL ########
SQL_COL = {"china_steel": ["year", "china_steel_mt", "world_steel_mt"]}
PK = {"china_steel": ["year"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
