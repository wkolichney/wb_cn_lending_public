"""
World Bank sector crosswalk config (manual).

Source doc: draft/research/SectorandThemeremapv2crosswalk.pdf
  ("Sector and Theme Operational Coding Remap", WB, 22-Feb-17)
  p2-3  old (2007-16) sector code -> FY17 code(s) + % weight
  p4-6  FY17 sector codes (level 1 major, level 2 sector)
  p7-9  old (2007-16) sector code names

Data this is keyed to: dataset/import/api/wb_project.xlsx, sheet "Sectors",
column "Sector" (names only, no codes). 256 distinct names after .str.strip()
(8 names have a trailing space in the Excel). Strip before lookup.

How it fits together:
  Excel row (project_id, Sector, Sector Percent)
    -> SECTOR_NAME_TO_FY17[Sector] = [(fy17_code, weight), ...], basis
    -> weighted_pct = Sector Percent * weight          (one row per fy17_code)
    -> major = fy17_code[0] + "X"                     (e.g. "TI" -> "TX")
    -> FY17_MAJOR[major] = (major name, condensed sector, infrastructure)

basis values (say how sure the mapping is):
  "fy17"       name is the FY17 name (data prefix "FY17 - "), matched to the PDF p4-6 code by name
  "pdf_new"    unprefixed name that matches a PDF p4-6 FY17 name
  "pdf_remap"  name matches a PDF p7-9 old name; codes + weights copied from PDF p2-3
  "manual"     not in the PDF. Claude's judgment, 2026-12-09. Review before promoting.

Rule used for "manual": stay inside the FY17 major that matches the WB's own
Major Sector for that row, unless that major has no FY17 equivalent
((Historic)Multisector, Environment, Economic Policy, PSD, Urban Development,
Sector not applicable). Rows that fit nowhere go to "ZZ" (made-up code,
condensed "Other (historic)", not infrastructure).
"""

# ---------------------------------------------------------------- FY17 majors
# major code -> (FY17 major name [PDF p4-6], condensed sector, infrastructure 0/1)
# condensed names + infra flags copied from draft.ipynb infrastructure_mapping
FY17_MAJOR = {
    "AX": ("Agriculture, Fishing and Forestry", "Agriculture", 0),  # 0 per Tianyi, Nov/Dec
    "EX": ("Education", "Education", 0),
    "LX": ("Energy and Extractives", "Energy & Extractives", 1),
    "FX": ("Financial Sector", "Financial Sector", 0),
    "HX": ("Health", "Health", 0),
    "YX": ("Industry, Trade and Services", "Industry & Trade/Ser", 1),
    "CX": ("Information and Communications Technologies", "Info & Communication", 1),
    "BX": ("Public Administration", "Public Admin", 0),
    "SX": ("Social Protection", "Social Protection", 0),  # PDF calls it "Social Support"
    "TX": ("Transportation", "Transportation", 1),
    "WX": ("Water, Sanitation and Waste Management", "Water/Sanit/Waste", 1),
    "ZX": ("Other (historic, no FY17 major)", "Other (historic)", 0),  # NOT a WB code
}

# ---------------------------------------------------------------- FY17 sectors
# level-2 code -> FY17 name, PDF p4-6
FY17_SECTOR = {
    "AB": "Agricultural Extension, Research, and Other Support Activities",
    "AF": "Fisheries",
    "AH": "Crops",
    "AI": "Irrigation and Drainage",
    "AK": "Public Administration - Agriculture, Fishing & Forestry",
    "AL": "Livestock",
    "AT": "Forestry",
    "AZ": "Other Agriculture, Fishing and Forestry",
    "EC": "Early Childhood Education",
    "EF": "Public Administration - Education",
    "EL": "Adult, Basic and Continuing Education",
    "EP": "Primary Education",
    "ES": "Secondary Education",
    "ET": "Tertiary Education",
    "EW": "Workforce Development/Skills",
    "EZ": "Other Education",
    "LB": "Renewable Energy Biomass",
    "LC": "Oil and Gas",
    "LH": "Renewable Energy Hydro",
    "LI": "Renewable Energy Generation - Geothermal",
    "LM": "Mining",
    "LN": "Non-Renewable Energy Generation",
    "LP": "Public Administration - Energy and Extractives",
    "LT": "Energy Transmission and Distribution",
    "LU": "Renewable Energy Solar",
    "LW": "Renewable Energy Wind",
    "LZ": "Other Energy and Extractives",
    "FA": "Banking Institutions",
    "FD": "Insurance and Pension",
    "FK": "Capital Markets",
    "FL": "Other Non-bank Financial Institutions",
    "FP": "Public Administration - Financial Sector",
    "HF": "Public Administration - Health",
    "HG": "Health",
    "HQ": "Health Facilities and Construction",
    "SA": "Social Support",
    "SG": "Public Administration - Social Protection",
    "YA": "Agricultural markets, commercialization and agri-business",
    "YF": "Public Administration - Industry, Trade and Services",
    "YH": "Housing Construction",
    "YM": "Manufacturing",
    "YS": "Services",
    "YT": "Tourism",
    "YY": "Trade",
    "YZ": "Other Industry, Trade and Services",
    "CF": "Public Administration - Information and Communications Technologies",
    "CI": "ICT Infrastructure",
    "CS": "ICT Services",
    "CZ": "Other Information and Communications Technologies",
    "BC": "Central Government (Central Agencies)",
    "BG": "Law and Justice",
    "BH": "Sub National Government",
    "BZ": "Other Public Administration",
    "TC": "Urban Transport",
    "TF": "Public Administration - Transportation",
    "TI": "Rural and Inter-Urban Roads",
    "TP": "Ports/Waterways",
    "TV": "Aviation",
    "TW": "Railways",
    "TZ": "Other Transportation",
    "WA": "Sanitation",
    "WB": "Waste Management",
    "WC": "Water Supply",
    "WF": "Public Administration - Water, Sanitation and Waste Management",
    "WZ": "Other Water Supply, Sanitation and Waste Management",
    "ZZ": "Other (historic, no FY17 sector)",  # NOT a WB code
}

# ---------------------------------------------------------------- PDF p2-3
# old (2007-16) code -> [(FY17 code, weight)], copied from the PDF table.
# Kept for reference / audit; SECTOR_NAME_TO_FY17 below is what gets used.
# (OCR misread WD's 3rd target as "RZ"; the page image says BZ.)
OLD_CODE_REMAP = {
    "AB": [("AB", 1.0)], "AH": [("AH", 1.0)], "AI": [("AI", 1.0)],
    "AJ": [("AF", 0.5), ("AL", 0.5)],
    "AT": [("AT", 1.0)], "AZ": [("AZ", 1.0)],
    "BC": [("BC", 1.0)], "BE": [("SG", 1.0)], "BG": [("BG", 1.0)], "BH": [("BH", 1.0)],
    "BK": [("HF", 1.0)], "BL": [("AK", 1.0)], "BM": [("CF", 1.0)], "BN": [("EF", 1.0)],
    "BO": [("FP", 1.0)], "BQ": [("HF", 1.0)], "BS": [("SG", 1.0)], "BT": [("YF", 1.0)],
    "BU": [("LP", 1.0)], "BV": [("TF", 1.0)], "BW": [("WF", 1.0)], "BZ": [("BZ", 1.0)],
    "CA": [("CS", 0.5), ("CF", 0.25), ("CZ", 0.25)],
    "CT": [("CI", 1.0)], "CZ": [("CZ", 1.0)],
    "EC": [("EC", 1.0)], "EL": [("EL", 1.0)], "EP": [("EP", 1.0)], "ES": [("ES", 1.0)],
    "ET": [("ET", 1.0)], "EV": [("EW", 1.0)], "EZ": [("EZ", 1.0)],
    "FA": [("FA", 1.0)], "FB": [("FD", 1.0)],
    "FC": [("FA", 0.5), ("FL", 0.5)],
    "FD": [("FD", 1.0)],
    "FG": [("FL", 0.5), ("YS", 0.5)],
    "FH": [("FA", 0.75), ("FL", 0.25)],
    "FI": [("FA", 0.75), ("FL", 0.25)],
    "FK": [("FK", 1.0)], "FL": [("FL", 1.0)],
    "FR": [("FL", 0.5), ("YS", 0.5)],
    "FZ": [("FL", 1.0)],
    "JA": [("HG", 1.0)], "JB": [("SA", 1.0)],
    "LA": [("LZ", 1.0)], "LC": [("LC", 1.0)], "LG": [("LN", 1.0)], "LH": [("LH", 1.0)],
    "LM": [("LM", 1.0)],
    "LR": [("LI", 0.25), ("LB", 0.25), ("LU", 0.25), ("LW", 0.25)],
    "LS": [("LM", 1.0)], "LT": [("LT", 1.0)], "LZ": [("LZ", 1.0)],
    "TC": [("TC", 1.0)], "TI": [("TI", 1.0)], "TP": [("TP", 1.0)], "TV": [("TV", 1.0)],
    "TW": [("TW", 1.0)], "TZ": [("TZ", 1.0)],
    "WA": [("WA", 1.0)], "WB": [("WB", 1.0)], "WC": [("WC", 1.0)],
    "WD": [("WZ", 0.70), ("TZ", 0.15), ("BZ", 0.15)],
    "WT": [("WA", 1.0)], "WV": [("WA", 1.0)], "WZ": [("WZ", 1.0)],
    "YA": [("YA", 1.0)], "YC": [("YH", 1.0)], "YD": [("YZ", 1.0)], "YW": [("YZ", 1.0)],
    "YY": [("YY", 1.0)], "YZ": [("YZ", 1.0)],
}


def _one(code, basis, note=""):
    return ([(code, 1.0)], basis, note)


def _old(old_code, note=""):
    return (OLD_CODE_REMAP[old_code], "pdf_remap", f"old {old_code}" + (f"; {note}" if note else ""))


# ---------------------------------------------------------------- the mapping
# Excel "Sector" name (stripped) -> ([(FY17 code, weight)], basis, note)
SECTOR_NAME_TO_FY17 = {
    # ---- FY17 vintage ("FY17 - " prefix) --------------------------------
    "FY17 - Agricultural Extension, Research, and Other Support Activities": _one("AB", "fy17"),
    "FY17 - Crops": _one("AH", "fy17"),
    "FY17 - Fisheries": _one("AF", "fy17"),
    "FY17 - Forestry": _one("AT", "fy17"),
    "FY17 - Irrigation and Drainage": _one("AI", "fy17"),
    "FY17 - Livestock": _one("AL", "fy17"),
    "FY17 - Other Agriculture, Fishing and Forestry": _one("AZ", "fy17"),
    "FY17 - Public Administration - Agriculture, Fishing & Forestry": _one("AK", "fy17"),
    "FY17 - Adult, Basic and Continuing Education": _one("EL", "fy17"),
    "FY17 - Early Childhood Education": _one("EC", "fy17"),
    "FY17 - Other Education": _one("EZ", "fy17"),
    "FY17 - Primary Education": _one("EP", "fy17"),
    "FY17 - Public Administration - Education": _one("EF", "fy17"),
    "FY17 - Secondary Education": _one("ES", "fy17"),
    "FY17 - Tertiary Education": _one("ET", "fy17"),
    "FY17 - Workforce Development and Vocational Education": _one("EW", "fy17", "PDF: Workforce Development/Skills"),
    "FY17 - Energy Transmission and Distribution": _one("LT", "fy17"),
    "FY17 - Mining": _one("LM", "fy17"),
    "FY17 - Non-Renewable Energy Generation": _one("LN", "fy17"),
    "FY17 - Oil and Gas": _one("LC", "fy17"),
    "FY17 - Other Energy and Extractives": _one("LZ", "fy17"),
    "FY17 - Public Administration - Energy and Extractives": _one("LP", "fy17"),
    "FY17 - Renewable Energy Biomass": _one("LB", "fy17"),
    "FY17 - Renewable Energy Geothermal": _one("LI", "fy17"),
    "FY17 - Renewable Energy Hydro": _one("LH", "fy17"),
    "FY17 - Renewable Energy Solar": _one("LU", "fy17"),
    "FY17 - Renewable Energy Wind": _one("LW", "fy17"),
    "FY17 - Banking Institutions": _one("FA", "fy17"),
    "FY17 - Capital Markets": _one("FK", "fy17"),
    "FY17 - Insurance and Pension": _one("FD", "fy17"),
    "FY17 - Other Non-bank Financial Institutions": _one("FL", "fy17"),
    "FY17 - Public Administration - Financial Sector": _one("FP", "fy17"),
    "FY17 - Health": _one("HG", "fy17"),
    "FY17 - Health Facilities and Construction": _one("HQ", "fy17"),
    "FY17 - Public Administration - Health": _one("HF", "fy17"),
    "FY17 - Agricultural markets, commercialization and agri-business": _one("YA", "fy17"),
    "FY17 - Housing Construction": _one("YH", "fy17"),
    "FY17 - Manufacturing": _one("YM", "fy17"),
    "FY17 - Other Industry, Trade and Services": _one("YZ", "fy17"),
    "FY17 - Public Administration - Industry, Trade and Services": _one("YF", "fy17"),
    "FY17 - Services": _one("YS", "fy17"),
    "FY17 - Tourism": _one("YT", "fy17"),
    "FY17 - Trade": _one("YY", "fy17"),
    "FY17 - ICT Infrastructure": _one("CI", "fy17"),
    "FY17 - ICT Services": _one("CS", "fy17"),
    "FY17 - Other Information and Communications Technologies": _one("CZ", "fy17"),
    "FY17 - Public Administration - Information and Communications Technologies": _one("CF", "fy17"),
    "FY17 - Central Government (Central Agencies)": _one("BC", "fy17"),
    "FY17 - Law and Justice": _one("BG", "fy17"),
    "FY17 - Other Public Administration": _one("BZ", "fy17"),
    "FY17 - Sub-National Government": _one("BH", "fy17"),
    "FY17 - Public Administration - Social Protection": _one("SG", "fy17"),
    "FY17 - Social Protection": _one("SA", "fy17", "PDF: Social Support"),
    "FY17 - Aviation": _one("TV", "fy17"),
    "FY17 - Other Transportation": _one("TZ", "fy17"),
    "FY17 - Ports/Waterways": _one("TP", "fy17"),
    "FY17 - Public Administration - Transportation": _one("TF", "fy17"),
    "FY17 - Railways": _one("TW", "fy17"),
    "FY17 - Rural and Inter-Urban Roads": _one("TI", "fy17"),
    "FY17 - Urban Transport": _one("TC", "fy17"),
    "FY17 - Other Water Supply, Sanitation and Waste Management": _one("WZ", "fy17"),
    "FY17 - Public Administration - Water, Sanitation and Waste Management": _one("WF", "fy17"),
    "FY17 - Sanitation": _one("WA", "fy17"),
    "FY17 - Waste Management": _one("WB", "fy17"),
    "FY17 - Water Supply": _one("WC", "fy17"),

    # ---- Agriculture (unprefixed + Historic) ------------------------------
    "Agricultural Extension, Research, and Other Support Activities": _one("AB", "pdf_new"),
    "Crops": _one("AH", "pdf_new"),
    "Fisheries": _one("AF", "pdf_new"),
    "Forestry": _one("AT", "pdf_new"),
    "Irrigation and Drainage": _one("AI", "pdf_new"),
    "Livestock": _one("AL", "pdf_new"),
    "Other Agriculture, Fishing and Forestry": _one("AZ", "pdf_new"),
    "Other - Agriculture, Fishing, and Forestry": _one("AZ", "manual"),
    "Public Administration - Agriculture, Fishing, and Forestry": _one("AK", "manual", "~old BL -> AK"),
    "Animal production": _one("AL", "manual", "old AJ is 'Animal Production and Fishing' (AF/AL 50/50); no fishing here"),
    "(Historic)Agency reform": _one("AK", "manual"),
    "(Historic)Agricultural credit": _one("AZ", "manual", "kept in AX; could be FL"),
    "(Historic)Agricultural extension": _one("AB", "manual"),
    "(Historic)Agriculture adjustment": _one("AZ", "manual"),
    "(Historic)Agro-industry and marketing": _one("AZ", "manual", "REVIEW: name ~ old YA -> YA (Industry, infra=1); kept in AX because WB filed it under Agriculture"),
    "(Historic)Annual crops": _one("AH", "manual"),
    "(Historic)Perennial crops": _one("AH", "manual"),
    "(Historic)Other agriculture": _one("AZ", "manual"),
    "(Historic)Research": _one("AB", "manual"),

    # ---- Education ---------------------------------------------------------
    "Adult, Basic and Continuing Education": _one("EL", "pdf_new"),
    "Adult Basic and Continuing Education": _one("EL", "pdf_new", "missing comma variant"),
    "Early Childhood Education": _one("EC", "pdf_new"),
    "Primary Education": _one("EP", "pdf_new"),
    "Secondary Education": _one("ES", "pdf_new"),
    "Tertiary Education": _one("ET", "pdf_new"),
    "Other Education": _one("EZ", "pdf_new"),
    "Public Administration - Education": _one("EF", "pdf_new"),
    "Lower Secondary General Education": _one("ES", "manual"),
    "Upper Secondary General Education": _one("ES", "manual"),
    "Technical-Vocational Education and Skills Training": _one("EW", "manual"),
    "Vocational training": _old("EV"),
    "(Historic)Distance education/education technology": _one("EZ", "manual"),
    "(Historic)Education adjustment": _one("EZ", "manual"),
    "(Historic)Other education": _one("EZ", "manual"),
    "(Historic)System reform and capacity building": _one("EF", "manual"),

    # ---- Energy ------------------------------------------------------------
    "Oil and Gas": _one("LC", "pdf_new"),
    "Other Energy and Extractives": _one("LZ", "pdf_new"),
    "Renewable Energy Biomass": _one("LB", "pdf_new"),
    "Energy efficiency in Heat and Power": _old("LA"),
    "Renewable energy": _old("LR", "name ~ 'Other Renewable Energy'"),
    "Power": _one("LZ", "manual", "generic; can't split generation vs T&D"),
    # "Energy and Mineral Resources" major (newer than FY17, not in PDF)
    "Energy Generation - Bioenergy": _one("LB", "manual"),
    "Energy Generation - Geothermal": _one("LI", "manual"),
    "Energy Generation - Hydro": _one("LH", "manual"),
    "Energy Generation - Non-Renewable": _one("LN", "manual"),
    "Energy Generation - Solar": _one("LU", "manual"),
    "Energy Generation - Wind": _one("LW", "manual"),
    "Energy Networks and Storage": _one("LT", "manual"),
    "Gases for Energy Transition": _one("LC", "manual"),
    "Mining Sustainability and Mine Closure": _one("LM", "manual"),
    "Other - Energy and Mineral Resources": _one("LZ", "manual"),
    "Public Administration - Energy": _one("LP", "manual"),
    # (Historic)Electric Power & Other Energy / Oil & Gas / Mining
    "(Historic)Distribution and transmission": _one("LT", "manual"),
    "(Historic)Electric power and other energy adjustment": _one("LZ", "manual"),
    "(Historic)Hydro": _one("LH", "manual"),
    "(Historic)Other power and energy conversion": _one("LZ", "manual"),
    "(Historic)Thermal": _one("LN", "manual", "~old LG Thermal Power Generation -> LN"),
    "(Historic)Oil and gas adjustment": _one("LC", "manual"),
    "(Historic)Oil and gas exploration and development": _one("LC", "manual"),
    "(Historic)Oil and gas transportation": _one("LC", "manual"),
    "(Historic)Refining, storage and distribution": _one("LC", "manual"),
    "(Historic)Other fuels": _one("LZ", "manual"),
    "(Historic)Mining and other extractive": _one("LM", "manual", "~old LS -> LM"),

    # ---- Financial ---------------------------------------------------------
    "Banking Institutions": _one("FA", "pdf_new"),
    "Capital Markets": _one("FK", "pdf_new"),
    "Public Administration - Financial Sector": _one("FP", "pdf_new"),
    "Insurance and Pensions": _one("FD", "manual", "PDF: Insurance and Pension"),
    "Other - Non-Bank Financial Institutions": _one("FL", "manual"),
    "Credit Reporting and Secured Transactions": _old("FR", "crosses into YX (infra=1)"),
    "Payments, settlements, and remittance systems": _old("FG", "crosses into YX (infra=1)"),
    "Housing finance": _old("FC"),
    "Micro- and SME finance": _old("FH", "FH and FI (Microfinance) have the same split"),
    "General finance sector": _old("FZ", "name ~ 'General Finance'"),
    "(Historic)Financial adjustment": _one("FL", "manual"),
    "(Historic)Financial sector development": _one("FL", "manual"),
    "(Historic)Other finance": _one("FL", "manual"),

    # ---- Health ------------------------------------------------------------
    "Health": _one("HG", "pdf_new", "also = old JA -> HG"),
    "Health Facilities and Construction": _one("HQ", "pdf_new"),
    "Public Administration - Health": _one("HF", "pdf_new"),
    "Other social services": _old("JB", "under (Historic)Health major; lands in SX"),
    "(Historic)Basic health": _one("HG", "manual"),
    "(Historic)HIV/AIDS": _one("HG", "manual"),
    "(Historic)Hospitals, secondary and tertiary": _one("HG", "manual", "could be HQ"),
    "(Historic)Other population, health and nutrition": _one("HG", "manual"),
    "(Historic)Population, health and nutrition adjustment": _one("HG", "manual"),
    "(Historic)Primary health, including reproductive health, child health and health promotion": _one("HG", "manual"),
    "(Historic)Reform and financing": _one("HF", "manual"),
    "(Historic)Specific diseases, including malaria, TB, others": _one("HG", "manual"),
    "(Historic)Targeted health": _one("HG", "manual"),

    # ---- Industry, Trade and Services --------------------------------------
    "Agricultural markets, commercialization and agri-business": _one("YA", "pdf_new"),
    "Agricultural Markets, Commercialization, Agri-Business and Agriculture finance": _one("YA", "manual"),
    "Agro-industry": _one("YA", "manual", "~old YA Agro-Industry, Marketing and Trade"),
    "Housing Construction": _one("YH", "pdf_new"),
    "Housing construction": _old("YC"),
    "Manufacturing": _one("YM", "pdf_new"),
    "Services": _one("YS", "pdf_new"),
    "Tourism": _one("YT", "pdf_new"),
    "Trade": _one("YY", "pdf_new"),
    "Other Industry, Trade and Services": _one("YZ", "pdf_new"),
    "Other - Industry, Trade, and Services": _one("YZ", "manual"),
    "Public Administration - Industry, Trade, and Services": _one("YF", "manual"),
    "Other industry": _old("YW"),
    "Petrochemicals and fertilizers": _old("YD"),
    "(Historic)Fertilizer and other chemicals": _one("YZ", "manual", "~old YD -> YZ"),
    "(Historic)Industrial adjustment": _one("YZ", "manual"),
    "(Historic)Industrial restructuring": _one("YZ", "manual"),
    "(Historic)Other industry": _one("YZ", "manual", "~old YW -> YZ"),
    "(Historic)Small scale enterprise": _one("YZ", "manual", "REVIEW: also under (Historic)PSD; could be FH -> FA/FL (Financial, infra=0)"),
    "(Historic)Tourism": _one("YT", "manual"),
    "(Historic)Trade": _one("YY", "manual", "under (Historic)Economic Policy"),
    "(Historic)Urban housing": _one("YH", "manual", "~old YC -> YH; under (Historic)Urban Development"),

    # ---- ICT ---------------------------------------------------------------
    "Other Information and Communications Technologies": _one("CZ", "pdf_new"),
    "Telecommunications": _old("CT"),
    "Media": _one("CZ", "manual"),
    "Postal services": _one("CZ", "manual"),
    "(Historic)Telecommunications and informatics": _one("CI", "manual", "mix of old CT (->CI) and CA (->CS/CF/CZ)"),
    # "Digital Development" major (newer than FY17, not in PDF)
    "Cybersecurity": _one("CZ", "manual"),
    "Digital Economy - Digital Industry": _one("CS", "manual"),
    "Digital Government - Public Administration": _one("CF", "manual"),
    "Digital Infrastructure": _one("CI", "manual"),
    "Digital Social Sectors": _one("CZ", "manual"),

    # ---- Public Administration ---------------------------------------------
    "Central Government (Central Agencies)": _one("BC", "pdf_new"),
    "Law and Justice": _one("BG", "pdf_new"),
    "Other Public Administration": _one("BZ", "pdf_new"),
    "Other - Public Administration": _one("BZ", "manual"),
    "Sub-National Government": _one("BH", "pdf_new"),
    "Compulsory pension and unemployment insurance": _old("BE", "under Public Administration major; lands in SX"),
    "(Historic)Civil service reform": _one("BC", "manual"),
    "(Historic)Decentralization": _one("BH", "manual"),
    "(Historic)Institutional Development": _one("BZ", "manual"),
    "(Historic)Judicial reform": _one("BG", "manual"),
    "(Historic)Other public sector management": _one("BZ", "manual"),
    "(Historic)Privatization": _one("BZ", "manual", "also under (Historic)PSD"),
    "(Historic)Public enterprise reform": _one("BZ", "manual"),
    "(Historic)Public financial management": _one("BC", "manual"),
    "(Historic)Public sector management adjustment": _one("BZ", "manual"),

    # ---- Social Protection -------------------------------------------------
    "Social Protection": _one("SA", "manual", "FY17 name for SA in data"),
    "Public Administration - Social Protection": _one("SG", "pdf_new"),
    "(Historic)Labor markets and employment": _one("SA", "manual"),
    "(Historic)Other social protection": _one("SA", "manual"),
    "(Historic)Pensions and social insurance": _one("SA", "manual"),
    "(Historic)Social funds": _one("SA", "manual"),
    "(Historic)Social protection adjustment": _one("SA", "manual"),
    # "Social Sustainability and Inclusion" major (newer than FY17, not in PDF)
    "Public Administration - Social Risk Management": _one("SG", "manual"),
    "Social Cohesion and Resilience": _one("SA", "manual"),
    "Social Inclusion": _one("SA", "manual"),

    # ---- Transportation ----------------------------------------------------
    "Aviation": _one("TV", "pdf_new"),
    "Ports/Waterways": _one("TP", "pdf_new"),
    "Railways": _one("TW", "pdf_new"),
    "Rural and Inter-Urban Roads": _one("TI", "pdf_new"),
    "Urban Transport": _one("TC", "pdf_new"),
    "Other Transportation": _one("TZ", "pdf_new"),
    "Other - Transportation": _one("TZ", "manual"),
    "Public Administration - Transportation": _one("TF", "pdf_new"),
    "Roads and highways": _one("TI", "manual", "~old TI Rural and Inter-Urban Roads and Highways"),
    "(Historic)Highways": _one("TI", "manual"),
    "(Historic)Rural roads": _one("TI", "manual"),
    "(Historic)Urban transport": _one("TC", "manual"),
    "(Historic)Other transportation": _one("TZ", "manual"),
    "(Historic)Transportation adjustment": _one("TZ", "manual"),

    # ---- Water, Sanitation and Waste ---------------------------------------
    "Sanitation": _one("WA", "pdf_new"),
    "Waste Management": _one("WB", "pdf_new"),
    "Water Supply": _one("WC", "pdf_new"),
    "Other Water Supply, Sanitation and Waste Management": _one("WZ", "pdf_new"),
    "Other - Water, Sanitation, and Solid Waste Management": _one("WZ", "manual"),
    "Public Administration - Water, Sanitation, and Solid Waste Management": _one("WF", "manual", "~old BW -> WF"),
    "Solid Waste Management": _old("WB"),
    "Flood protection": _old("WD", "crosses into TX and BX"),
    "Sewerage": _one("WA", "manual", "~old WT/WV wastewater -> WA"),
    "Water Resources": _one("WZ", "manual"),
    "(Historic)Urban water supply": _one("WC", "manual"),
    "(Historic)Rural water supply and sanitation": _one("WZ", "manual"),
    "(Historic)Other water supply and sanitation": _one("WZ", "manual"),
    "(Historic)Water supply and sanitation adjustment": _one("WZ", "manual"),
    "(Historic)Pollution control / waste management": _one("WB", "manual", "under (Historic)Environment"),

    # ---- no FY17 home -> ZZ / "Other (historic)", not infrastructure --------
    **{name: _one("ZZ", "manual", "no FY17 major for this historic major") for name in [
        "(Historic)Macro/non-trade", "(Historic)Other economic policy",          # Economic Policy
        "(Historic)Environment adjustment", "(Historic)Environmental institutions",
        "(Historic)Natural resources management", "(Historic)Other environment",  # Environment
        "(Historic)Economic management", "(Historic)Non-sector specific",
        "(Historic)Pre-investment / portfolio development",
        "(Historic)Trade policy reform",                                          # Multisector
        "(Historic)Business environment",                                         # PSD
        "(Historic)Sector not applicable",
        "(Historic)Other urban development", "(Historic)Urban development adjustment",
        "(Historic)Urban environment", "(Historic)Urban management",              # Urban Development
    ]},
}
