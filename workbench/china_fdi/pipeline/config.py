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
OUT_DIR = f"{ROOT_PATH}workbench/china_fdi/pipeline/_out/"

######## dataset specific ########
# IMF Direct Investment Positions by counterpart (DIP, "formerly CDIS"), SDMX 3.0, CSV.
# There is no "DIS" dataflow (403, checked 12/20/2026). IMF.STA also has a frozen vintage
# DIP_2025_DECEMBER_VINTAGE if a fixed release is ever needed instead of the live one.
# path = /data/{context}/{agencyID}/{resourceID}/{version}/{key}
#   version "+"    = latest stable (12.0.1 on 12/20/2026); the snapshot keeps STRUCTURE_ID
# key = COUNTRY . DV_TYPE . INDICATOR . COUNTERPART_COUNTRY . FREQUENCY
#   COUNTRY *      = every host economy (reports what it RECEIVED, "inward")
#   DV_TYPE *      = both O (host reported it) and SCC (derived from the counterpart's report)
#   INWD_D_NETLA_FALL_ALL = inward direct investment POSITION (a STOCK, not a flow), all instruments
# Checked 12/20/2026: same 16,119 cells and values as the old SDMX 2.1 pull.
DIP_URL = ("https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/DIP/+/"
           "*.*.INWD_D_NETLA_FALL_ALL.CHN+HKG+MAC.A")
DIP_HEADERS = {"Accept": "application/vnd.sdmx.data+csv;version=2.0.0"}
RAW_SNAPSHOT = f"{ROOT_PATH}dataset/import/api/_cache/china_fdi_raw.csv"
FRESH_PULL = False

RAW_COL = ["COUNTRY", "DV_TYPE", "COUNTERPART_COUNTRY", "TIME_PERIOD", "OBS_VALUE", "STATUS"]
# DECISION: prefer what the host reported (O); fall back to China's side (SCC) per counterpart.
DV_PREFERENCE = ["O", "SCC"]
# Validation of that fallback (step 2b): where both sides report, how close is SCC to O?
AGREE_BANDS = [0.10, 0.25, 0.50]   # share of pairs with SCC within +-10% / 25% / 50% of O (log scale)
MIN_LOG_CORR = 0.8                 # below this, warn that SCC may not stand in for O
# DECISION (12/20/2026): export BOTH definitions and let the authors choose:
#   CHN+HKG+MAC (HK is a big conduit for Mainland FDI; also holds non-Chinese money) and
#   CHN only (matches AidData, whose lenders are all PRC entities). Taiwan excluded.
CHINA = ["CHN", "HKG", "MAC"]   # order sets fdi_chn_hkg_mac_missing, e.g. "HKG+MAC"
MAINLAND = "CHN"
# DECISION (12/20/2026): the CHN+HKG+MAC total is NULL unless Mainland or HK has a value.
# Checked: all 766 borrower-years with only Macao had Mainland and HK confidential (STATUS C),
# and 765 of them summed to 0, a fake "no Chinese FDI".
NEED_ONE_OF = ["CHN", "HKG"]

# IMF codes that aren't ISO3 for a borrower (checked 12/19/2026)
ISO3_RECODE = {"KOS": "XKX", "WBG": "PSE"}

# OBS_VALUE is US dollars (SCALE=6 is display only). Checked 12/19/2026: NGA from Mainland,
# reported, 2024 = 4.9e8, in line with DBnomics CDIS (US$ millions) ~3e2 for 2022.
VALUE_RANGE = (-5e11, 5e12)

# China as host = FDI into China from HK/Macao (round-tripping), not "Chinese FDI abroad"
EXCLUDE_HOST = ["CHN"]

YEAR_MIN, YEAR_MAX = 2009, 2025   # DIP/CDIS starts in 2009: 2000-2008 has no IMF source
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

######## SQL ########
SQL_COL = {"china_fdi": ["iso3", "year",
                         "fdi_stock_chn_hkg_mac_usd", "fdi_source_chn_hkg_mac", "fdi_chn_hkg_mac_missing",
                         "fdi_stock_chn_usd", "fdi_source_chn"]}
PK = {"china_fdi": ["iso3", "year"]}
NOT_NULL = {"china_fdi": ["iso3", "year"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
