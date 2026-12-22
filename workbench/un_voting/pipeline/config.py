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
OUT_DIR = f"{ROOT_PATH}workbench/un_voting/pipeline/_out/"

######## dataset specific ########
# Bailey, Strezhnev & Voeten, Harvard Dataverse doi:10.7910/DVN/LEJUQZ (version 39.0, downloaded 12/19/2026)
UN_DIR = f"{ROOT_PATH}dataset/import/manual/un_voting/"
AGREE_PATH = f"{UN_DIR}AgreementScores.csv"            # dyad-year: agree + IdealPointDistance, COW codes only
DYADS_PATH = f"{UN_DIR}IdealPointDyads1946-2025.csv"   # used only for its COW -> iso3 pairs
AGREE_COL = ["ccode1", "ccode2", "year", "agree", "IdealPointDistance"]

# counterparts we care about: COW code -> label
COUNTERPART = {710: "CHN", 2: "USA"}

# COW -> iso3 fixes the dyads file doesn't give us (checked 12/19/2026):
#   990 Samoa only appears on the ccode2 side (the old loader read ccode1 only and lost it);
#       cow_to_iso3() reads both sides, this extra is a belt-and-braces guard
#   345 is coded YUG for every year, including Serbia after 2006. DECISION: treat as SRB
COW_EXTRA = {990: "WSM"}
ISO3_RECODE = {"YUG": "SRB"}

YEAR_MIN, YEAR_MAX = 2000, 2025
NOT_A_COUNTRY = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]

######## SQL ########
RENAME = {"IdealPointDistance": "ideal_point_distance"}
SQL_COL = {"un_voting": ["iso3", "year", "counterpart", "agree", "ideal_point_distance"]}
PK = {"un_voting": ["iso3", "year", "counterpart"]}
INSERT_OPTION = {"if_exists": "append", "index": False}
