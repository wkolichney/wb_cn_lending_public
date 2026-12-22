PID_TYPES = [
    'Project Information Document',
    'Project Information and Integrated Safeguards Data Sheet',
    'Program Information Document',
]

PROJECT_GRAIN_SQL = """    
    p.project_id,
    p.project_name,
    p.iso3,
    p.status,
    p.boardapprovaldate,
    p.loan_effective_date,
    p.closingdate,
    p.curr_project_cost,
    p.curr_ibrd_commitment,
    p.idacommamt,
    p.grantamt,
    p.curr_total_commitment,
    p.lendinginstr,
    p.envassesmentcategorycode,
    p.esrc_ovrl_risk_rate,
    p.projectfinancialtype
"""
DOC_TYPE = [
    'Project Information Document',
    'Project Information and Integrated Safeguards Data Sheet',
    'Program Information Document',
    'Procurement Plan',
    'Project Appraisal Document',
    'Implementation Status and Results Report',
    'Implementation Completion and Results Report',
]




DOC_SHORT = {
    'Project Information Document': 'pid',
    'Project Information and Integrated Safeguards Data Sheet': 'pid_isds',
    'Program Information Document': 'prog_id',
    'Project Appraisal Document': 'pad',
    'Procurement Plan': 'pp',
    'Implementation Status and Results Report': 'isr',
    'Implementation Completion and Results Report': 'icr',
}


WB_SHORT = {
    'SP.POP.TOTL':          'pop',
    'NY.GDP.MKTP.CD':       'gdp_usd',             # current US$
    'NY.GDP.PCAP.KD':       'gdp_pc_const',        # per capita, constant 2015 US$
    'NY.GDP.MKTP.KD.ZG':    'gdp_growth',
    'NY.GDP.TOTL.RT.ZS':    'resource_rents',
    'NY.GDP.PETR.RT.ZS':    'oil_rents',
    'NY.GDP.NGAS.RT.ZS':    'gas_rents',
    'BX.KLT.DINV.WD.GD.ZS': 'fdi_pct_gdp',
    'DT.DOD.DECT.GN.ZS':    'ext_debt_gni',
    'NE.TRD.GNFS.ZS':       'trade_pct_gdp',
    'BX.GSR.GNFS.CD':       'bop_exports_usd',     # trade fallback
    'BM.GSR.GNFS.CD':       'bop_imports_usd',     # trade fallback
    'FP.CPI.TOTL.ZG':       'inflation',
    'NY.GDP.DEFL.KD.ZG':    'inflation_deflator',  # CPI fallback
    'GOV_WGI_GE.EST':       'wgi_ge',
    'GOV_WGI_PV.EST':       'wgi_pv',
}

