import os
from dotenv import load_dotenv

ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"
load_dotenv(f"{ROOT_PATH}.env")

######## which database ########
# sloppy workbench has its own db (.env SQL_CON_SLOP -> wb_proj_doc_slop), so it never
# touches the user's wb_proj_doc_draft
SQL_CON = os.getenv("SQL_CON_SLOP")

######## sources ########
WB_PROJ_LOCAL = f"{ROOT_PATH}dataset/import/api/wb_project.xlsx"
SECTOR_OPTION = {"sheet_name": "Sectors", "skiprows": 1}   # header is row 2 here, not row 3
SECTOR_COL_MAP = {
    "Project ID": "project_id", "Major Sector": "major_sector_name",
    "Sector": "sector_name", "Sector Percent": "sector_percent",
}
WB_AS_OF_PATTERN = r"data as of (\d{1,2}/\d{1,2}/\d{4})"

AMOUNT_PATH = f"{ROOT_PATH}workbench/2026-12-03-insert_documents_sloppy/draft/api_project_amount.csv"

######## infrastructure mapping ########
# condensed sector -> ([WB major-sector names], is_infra)
# Copied from wb_cn_lending_old/attempt0/november_check/attempt1/sql_insert_scripts/insert_wb_sector_manual_id.py
INFRA_ORIGINAL = {
    "Agriculture": (["Agriculture, Fishing and Forestry", "FY17 - Agriculture, Fishing and Forestry"], 1),
    "Education": (["Education", "FY17 - Education"], 0),
    "Energy & Extractives": (["(Historic)Electric Power & Other Energy", "Energy and Mineral Resources",
                              "FY17 - Energy and Extractives"], 1),
    "Financial Sector": (["Financial Sector", "FY17 - Financial Sector"], 0),
    "Health": (["(Historic)Health and other social services", "FY17 - Health", "Health"], 0),
    "Industry & Trade/Ser": (["Industry", "FY17 - Industry, Trade and Services", "Industry, Trade and Services"], 1),
    "Info & Communication": (["FY17 - Information and Communications Technologies", "Digital Development"], 1),
    "Public Admin": (["FY17 - Public Administration", "Public Administration"], 0),
    "Social Protection": (["FY17 - Social Protection", "Social Protection",
                           "Social Sustainability and Inclusion"], 0),
    "Transportation": (["FY17 - Transportation", "Transportation"], 1),
    "Water/Sanit/Waste": (["FY17 - Water, Sanitation and Waste Management",
                           "Water, Sanitation and Waste Management"], 1),
}
# ADDED by Claude 2026-12-03, NOT in the original mapping: name variants of an
# already-mapped condensed sector that appear in the 11/26/2026 Excel. Review before promoting.
INFRA_ADDED = {
    "Energy & Extractives": (["Energy and Extractives", "(Historic)Oil & Gas", "(Historic)Mining"], 1),
    "Industry & Trade/Ser": (["(Historic)Industry"], 1),
    "Info & Communication": (["Information and Communications Technologies"], 1),
}
# INFRA_ADDED checked against the WB "Sector and Theme Operational Coding Remap" (22-Feb-17):
# Oil & Gas = LC -> LC, Mining = LM/LS -> LM, Industry = YW -> YZ; all land in LX / YX majors.

# Historic majors (Multisector, Urban Development, Environment, Economic Policy, Private Sector
# Development, Sector not applicable, Tourism) mix infra and non-infra sub-sectors, so they are
# mapped by SUB-SECTOR name (project_sector.sector_name) to a harmonized condensed sector.
# Basis: name-match to the crosswalk's old (2007-2016) sector list, then its remap to FY17 codes.
# The crosswalk does not list these pre-2007 names, so the name match is a judgment (Claude, 2026-12-03).
# No sector code in the crosswalk (only theme codes) -> "Other (historic)", not infra (user rule).
# sector_name -> (condensed_sector, is_infra, basis)
INFRA_HISTORIC = {
    "(Historic)Urban housing": ("Industry & Trade/Ser", 1, "YC Housing Construction -> YH"),
    "(Historic)Pollution control / waste management": ("Water/Sanit/Waste", 1, "WB Solid Waste Management -> WB"),
    "(Historic)Tourism": ("Industry & Trade/Ser", 1, "-> YT Tourism"),
    "(Historic)Trade": ("Industry & Trade/Ser", 1, "YY Other Domestic and International Trade -> YY"),
    "(Historic)Small scale enterprise": ("Financial Sector", 0, "FH SME Finance -> FA/FL"),
    **{name: ("Other (historic)", 0, "no sector code in crosswalk (theme only)") for name in [
        "(Historic)Macro/non-trade", "(Historic)Other economic policy",
        "(Historic)Environment adjustment", "(Historic)Environmental institutions",
        "(Historic)Natural resources management", "(Historic)Other environment",
        "(Historic)Economic management", "(Historic)Non-sector specific",
        "(Historic)Pre-investment / portfolio development", "(Historic)Trade policy reform",
        "(Historic)Business environment", "(Historic)Privatization",
        "(Historic)Sector not applicable",
        "(Historic)Other urban development", "(Historic)Urban development adjustment",
        "(Historic)Urban environment", "(Historic)Urban management",
    ]},
}

INSERT_OPTION = {"if_exists": "append", "index": False}
