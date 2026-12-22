import os
from dotenv import load_dotenv
load_dotenv()

######## run mode ########
# True: build + check everything, write pipeline/_out/*.csv, no database touched.
# False: also DELETE + INSERT into DB_TARGET (run create.sql there first).
DRY_RUN = False

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "test"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])

######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
C_ALT_PATH = f"{ROOT_PATH}dataset/import/manual/country_alternate.csv"
C_ALT_OPTION = {"keep_default_na": False, "na_values": [""]}
OUT_DIR = f"{ROOT_PATH}workbench/wb_indicator/pipeline/_out/"

######## dataset specific ########
WB_API = "https://api.worldbank.org/v2/country/all/indicator/{code}"
# raw API pull is saved once; delete it (or set FRESH_PULL) to re-pull
RAW_SNAPSHOT = f"{ROOT_PATH}dataset/import/api/_cache/wb_indicator_raw.csv"
FRESH_PULL = False

YEAR_MIN, YEAR_MAX = 2000, 2025

# (api source id, code): 2 = WDI, 3 = WGI
INDICATORS = [
    (2, "NY.GDP.TOTL.RT.ZS"),     # natural resource rents, % GDP
    (2, "NY.GDP.PETR.RT.ZS"),     # oil rents, % GDP (replaces Ross-Mahdavi oil, which ended 2014)
    (2, "NY.GDP.NGAS.RT.ZS"),     # natural gas rents, % GDP (replaces Ross-Mahdavi gas)
    (2, "BX.KLT.DINV.WD.GD.ZS"),  # FDI net inflows (all partners), % GDP
    (2, "DT.DOD.DECT.GN.ZS"),     # external debt stocks, % GNI (DRS reporters only)
    (2, "NY.GDP.PCAP.KD"),        # GDP per capita, constant 2015 US$
    (2, "NY.GDP.MKTP.KD.ZG"),     # GDP growth, annual %
    (2, "SP.POP.TOTL"),           # population
    (2, "NE.TRD.GNFS.ZS"),        # trade, % GDP
    (2, "BX.GSR.GNFS.CD"),        # BoP exports of goods+services, current US$ (trade fallback)
    (2, "BM.GSR.GNFS.CD"),        # BoP imports of goods+services, current US$ (trade fallback)
    (2, "NY.GDP.MKTP.CD"),        # GDP, current US$ (denominator for current-US$ numerators)
    (2, "FP.CPI.TOTL.ZG"),        # inflation, CPI
    (2, "NY.GDP.DEFL.KD.ZG"),     # inflation, GDP deflator (CPI fallback, e.g. Argentina)
    (3, "GOV_WGI_GE.EST"),        # government effectiveness
    (3, "GOV_WGI_PV.EST"),        # political stability
]

# WB regions that sit in country_alternate with an iso3-looking code. The API returns
# aggregate values for these codes too; they are not a country's value, so drop them.
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

######## SQL columns, per table, in insert order (parent -> child) ########
SQL_COL = {
    "wb_indicator": ["indicator_code", "indicator_name", "source_id"],
    "wb_indicator_value": ["iso3", "year", "indicator_code", "value"],
}
PK = {"wb_indicator": ["indicator_code"],
      "wb_indicator_value": ["iso3", "year", "indicator_code"]}

INSERT_OPTION = {"if_exists": "append", "index": False}
