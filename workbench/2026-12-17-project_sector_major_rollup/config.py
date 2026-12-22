# Major sector harmonization, split by WB sector taxonomy.
# Which dict applies to a project depends on its year; the 2025 taxonomy cutover date is not yet known.

# FY17 taxonomy (Revised July 1, 2016): FY17-prefixed, (Historic), and older names -> FY17 major sectors
RENAME_MAJOR_SECTOR_FY17_DICT = {
    'FY17 - Agriculture, Fishing and Forestry' : ['AX','Agriculture, Fishing and Forestry'], # FY17 (2016 taxonomy) has no oxford comma
    'FY17 - Public Administration' : ['BX', 'Public Administration'],
    'FY17 - Social Protection' : ['SX', 'Social Protection'],
    'Transportation' : ['TX', 'Transportation'],
    'FY17 - Water, Sanitation and Waste Management' : ['WX', 'Water, Sanitation and Waste Management'],
    'FY17 - Information and Communications Technologies' : ['CX', 'Information and Communications Technologies'],
    'Agriculture, Fishing and Forestry' : ['AX', 'Agriculture, Fishing and Forestry'],
    'Information and Communications Technologies' : ['CX', 'Information and Communications Technologies'],
    'Financial Sector' : ['FX', 'Financial Sector'],
    'Energy and Extractives' : ['LX', 'Energy and Extractives'],
    'FY17 - Education' : ['EX', 'Education'],
    'FY17 - Transportation' : ['TX', 'Transportation'],
    'Water, Sanitation and Waste Management' : ['WX', 'Water, Sanitation and Waste Management'],
    'FY17 - Industry, Trade and Services' : ['YX', 'Industry, Trade and Services'],
    'Public Administration' : ['BX', 'Public Administration'],
    'FY17 - Financial Sector' : ['FX', 'Financial Sector'],
    'FY17 - Health' : ['HX', 'Health'],
    'Education' : ['EX', 'Education'],
    '(Historic)Electric Power & Other Energy' : ['LX', 'Energy and Extractives'], # just energy and extractives, because the sub sectors under this are other types (hyrdo...)
    '(Historic)Oil & Gas' : ['LX', 'Energy and Extractives'], # but make the sub sectors for this Oil and Gas
    '(Historic)Health and other social services' : ['HX', 'Health'], #bunch social service sector stuff thrown in here tho under sector level 2
    'Industry, Trade and Services' : ['YX', 'Industry, Trade and Services'],
    '(Historic)Multisector' : ['', ''], #look back on, maybe null for now
    'FY17 - Energy and Extractives' : ['LX', 'Energy and Extractives'],
    '(Historic)Mining' : ['LX', 'Energy and Extractives'],
    'Health' : ['HX', 'Health'],
    '(Historic)Industry' : ['YX', 'Industry, Trade and Services'],
    '(Historic)Tourism' : ['YX', 'Industry, Trade and Services'], # sector level 2 can be Tourism tho
    '(Historic)Economic Policy' : ['YX', 'Industry, Trade and Services'], # but maybe sector level 2 would be Public Administration - Industry, Trade and Services
    '(Historic)Environment' : ['WX', 'Water, Sanitation and Waste Management'], # ??? sometimes waste management, sometimes (Historic)Environmental institutions, or (Historic)Natural resources management
    'Social Protection' : ['SX', 'Social Protection'],
    '(Historic)Sector not applicable' : ['', ''], #leave NA on purpose
    '(Historic)Private Sector Development' : ['YX', 'Industry, Trade and Services'], #cuz some of the sector2 where things like "business environment" or privatization, fitting new sector level 2 for this major sector
}

# 2025 taxonomy (June 2025): 2025-only names, plus names shared with FY17 -> 2025 major sectors
RENAME_MAJOR_SECTOR_2024_DICT = {
    'Agriculture, Fishing and Forestry' : ['AAX', 'Agriculture, Fishing, and Forestry'], # wb sector 2025 doc uses oxford comma
    'Public Administration' : ['BBX', 'Public Administration'],
    'Digital Development' : ['DDX', 'Digital Development'],
    'Education' : ['EEX', 'Education'],
    'Financial Sector' : ['FFX', 'Financial Sector'],
    'Health' : ['HHX', 'Health'],
    'Energy and Mineral Resources' : ['LLX', 'Energy and Mineral Resources'],
    'Social Sustainability and Inclusion' : ['NNX', 'Social Sustainability and Inclusion'], #social support?
    'Social Protection' : ['SSX', 'Social Protection'],
    'Transportation' : ['TTX', 'Transportation'],
    'Water, Sanitation and Waste Management' : ['WWX', 'Water, Sanitation, and Waste Management'],
    'Industry, Trade and Services' : ['YYX', 'Industry, Trade, and Services'],
}


URBAN_DEVELOPMENT_SUBSECTOR_REMAP = {
    'YX': ['(Historic)Urban housing'],
    'BX': ['(Historic)Urban management', '(Historic)Other urban development', '(Historic)Urban development adjustment'],
    'WX': ['(Historic)Urban environment']
}

