"""
COPIED 2026-12-03 from wb_cn_lending_old/attempt0/november_check/attempt1/null_review/common/r_sample.py.
Only change: EXPORTS points at regression5. R line numbers refer to the older R version.

Python replica of the sample the R script builds
(r_code/original/world_bank_bartik_rolling_LEAN.R, sections 2-5).

Every null analysis in null_review/ runs through this file, so "a null that
matters" always means "a null inside the rows the R regression would use".
The R line numbers are given next to each step; 01_r_filters/README.md explains
the why of each filter.

Two kinds of option exist:
  * R-faithful defaults: reproduce what the R code does today.
  * Counterfactual switches (pid='any', env='combined', trade='filled'):
    what the sample would look like after a proposed fix. They never change the
    R defaults, so a "before vs after" is always the same code with one switch.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# ── paths ────────────────────────────────────────────────────────────────────
ATTEMPT_DIR = Path(__file__).resolve().parents[2]          # november_check/attempt1
EXPORT_DIR = ATTEMPT_DIR / 'sql_export'
REVIEW_DIR = ATTEMPT_DIR / 'null_review'
CACHE_DIR = REVIEW_DIR / '_cache'

EXPORTS = {
    'reg5': Path('C:/Users/wkolichn/global_china_initiative/wb_cn_lending/dataset/export/old_regression/project_document_regression5.xlsx'),
}
CACHE_DIR = Path(__file__).resolve().parent / '_cache'

# R window (line 373-374). The Bartik first stage also uses 2000:2021 (line 1056).
YEAR_MIN, YEAR_MAX = 2000, 2021

# World Bank regional / income aggregates. Some regional projects carry one of
# these in `country.iso3` (AFW = Western and Central Africa, AFE, PSS, SAS, ...),
# so they pass R's !is.na(wb_iso3) filter although they are not countries and
# have no country-year controls. R keeps them until fixest drops them at F10.
WB_AGGREGATES = {
    'AFE', 'AFW', 'ARB', 'CEB', 'CSS', 'EAP', 'EAR', 'EAS', 'ECA', 'ECS', 'EMU', 'EUU',
    'FCS', 'HIC', 'HPC', 'IBD', 'IBT', 'IDA', 'IDB', 'IDX', 'LAC', 'LCN', 'LDC', 'LIC',
    'LMC', 'LMY', 'LTE', 'MEA', 'MIC', 'MNA', 'NAC', 'OED', 'OSS', 'PRE', 'PSS', 'PST',
    'SAS', 'SSA', 'SSF', 'SST', 'TEA', 'TEC', 'TLA', 'TMN', 'TSA', 'TSS', 'UMC', 'WLD',
}

# ── R control variables (Spec B, the default used in every table) ───────────
# R name -> export column it is built from, and what R does to a null there.
#   'drop'  : null stays NA, so fixest list-wise deletes the row
#   'zero'  : R replaces NA with 0 before the model (row kept, value invented)
#   'const' : not a real variable in the current R code
CONTROLS = {
    # project level
    'log_totalamt':        ('totalamt',                 'drop'),   # also an explicit filter, line 457
    'log_lendprojectcost': ('lendprojectcost',          'zero'),   # line 451
    'is_infra':            ('sector_1_is_infra',        'drop'),   # also an explicit filter, line 457
    'env_risk_num':        ('envassesmentcategorycode', 'drop'),   # A/B/C only, line 397
    # country-year: World Bank WDI / WGI
    'log_gdp':             ('NY.GDP.MKTP.KD',           'drop'),
    'log_pop':             ('SP.POP.TOTL',              'drop'),
    'gdp_growth':          ('NY.GDP.MKTP.KD.ZG',        'drop'),
    'resource_rents':      ('NY.GDP.TOTL.RT.ZS',        'drop'),
    'fdi_pct_gdp':         ('BX.KLT.DINV.WD.GD.ZS',     'drop'),
    'ext_debt_gni':        ('DT.DOD.DECT.GN.ZS',        'drop'),
    'inflation':           ('FP.CPI.TOTL.ZG',           'drop'),
    'trade_pct_gdp':       ('NE.TRD.GNFS.ZS',           'drop'),   # R overwrites the export's filled column, line 418
    'wgi_ge':              ('GOV_WGI_GE.EST',           'drop'),
    'wgi_pv':              ('GOV_WGI_PV.EST',           'drop'),
    # country-year: other sources
    'dac_oda_log':         ('dac_oda_received',         'zero'),   # line 412; NaN again if ODA < -1 (log of a negative)
    'ideal_pt_chn':        ('ideal_point_distance_chn', 'drop'),
    'ideal_pt_usa':        ('ideal_point_distance_usa', 'drop'),
    'china_exp_pct':       ('china_export_pct_gdp',     'drop'),
    'log_oil_prod':        ('oil_prod',                 'zero'),   # line 426
    'log_gas_prod':        ('gas_prod',                 'zero'),   # line 427
    'dsa_*':               ('dsa',                      'zero'),   # three dummies, NA -> 0 = "Low", line 434-436
    'sp_rating_num':       ('sp_rating',                'zero'),   # NA -> 0 = below "D", line 447
    'num_conflicts':       ('num_conflicts',            'drop'),   # export already fills 0
    'war':                 ('war',                      'drop'),
    'intrastate_conflict': ('intrastate_conflict',      'drop'),
    'conflict_active':     ('conflict_active',          'drop'),
    'polity2':             ('polity2',                  'drop'),
    'v2x_pubcorr':         ('v2x_pubcorr',              'drop'),
    'log_china_fdi_*':     ('china_fdi_flow',           'const'),  # lookup never built; set to 0, line 484-487
}

# Controls whose null removes the row in fixest (list-wise deletion).
# dac_oda_log is zero-filled first, but log(x + 1) is NaN again for the
# country-years where net ODA received is below -1 (net repayments), so fixest
# drops those rows too. It is checked like the 'drop' controls.
DROP_CONTROLS = [k for k, (_, how) in CONTROLS.items() if how == 'drop'
                 and k not in ('log_totalamt', 'is_infra', 'env_risk_num')] + ['dac_oda_log']
# Controls whose null R silently turns into 0.
ZERO_CONTROLS = [k for k, (_, how) in CONTROLS.items() if how == 'zero']

OUTCOMES = {
    'prep':  'log_prep_time',    # PID -> Board approval
    'impl':  'log_impl_time',    # Approval -> Closing
    'total': 'log_total_time',   # PID -> Closing
    'env':   'env_risk_num',     # 1/2/3 = C/B/A
}


# ── loading ──────────────────────────────────────────────────────────────────
def load_export(name: str) -> pd.DataFrame:
    """Read an export once, then reuse a parquet copy (Excel takes ~15 s)."""
    src = EXPORTS[name]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache = CACHE_DIR / f'{name}.parquet'
    if cache.exists() and cache.stat().st_mtime >= src.stat().st_mtime:
        return pd.read_parquet(cache)
    df = pd.read_excel(src)
    # mixed text/number object columns trip parquet; store them as text
    for c in df.columns[df.dtypes == object]:
        df[c] = df[c].astype('string')
    df.to_parquet(cache)
    return df


# ── helpers ──────────────────────────────────────────────────────────────────
def _days(later, earlier) -> pd.Series:
    return (pd.to_datetime(later).dt.normalize() - pd.to_datetime(earlier).dt.normalize()).dt.days.astype(float)


def _cap_outliers(x: pd.Series, p: float = 0.99) -> pd.Series:
    """R cap_outliers(): above the 99th percentile or negative -> NA (line 197-200).
    numpy 'linear' is R's default quantile type 7."""
    thr = np.nanquantile(x.to_numpy(dtype=float), p)
    return x.where(~((x > thr) | (x < 0)))


def _log1p_r(x: pd.Series) -> pd.Series:
    """R log(x + 1): NaN (not -inf) when x < -1, -inf when x == -1."""
    with np.errstate(invalid='ignore', divide='ignore'):
        out = np.log(x.astype(float) + 1)
    return out.replace(-np.inf, np.nan)


SP_MAP = {"AAA": 22, "AA+": 21, "AA": 20, "AA-": 19, "A+": 18, "A": 17, "A-": 16,
          "BBB+": 15, "BBB": 14, "BBB-": 13, "BB+": 12, "BB": 11, "BB-": 10,
          "B+": 9, "B": 8, "B-": 7, "CCC+": 6, "CCC": 5, "CCC-": 4,
          "CC": 3, "C": 2, "D": 1, "SD": 1, "RD": 1}

ESF_TO_ABC = {'High': 'A', 'Substantial': 'A', 'Moderate': 'B', 'Low': 'C'}  # user ranking 2026-12-04: H=3, S=3, M=2, L=1


# ── the pipeline ─────────────────────────────────────────────────────────────
def build_reg_df(raw: pd.DataFrame, pid: str = 'plain', env: str = 'abc',
                 trade: str = 'wdi', log=None) -> pd.DataFrame:
    """Return reg_df exactly as R builds it (one row per project that survives
    the explicit filters), with derived variables under their R names.

    pid   'plain'    : project_information_document_*  (what R uses)
          'any'      : pid_any_*  (PID + PID/ISDS + Program ID, reg6 only)
    env   'abc'      : envassesmentcategorycode A/B/C (what R uses)
          'combined' : also map ESF ratings H/S -> A, M -> B, L -> C (user ranking 2026-12-04)
    trade 'wdi'      : NE.TRD.GNFS.ZS (what R uses)
          'filled'   : the export's trade_pct_gdp (WDI, else BoP), reg6 only
    log   optional list; each explicit filter appends (step, rows_left).
    """
    steps = log if log is not None else []
    df = raw.copy()
    steps.append(('export rows', len(df)))

    # line 77-79: dates and approval year
    df['boardapprovaldate'] = pd.to_datetime(df['boardapprovaldate'])
    df['closingdate'] = pd.to_datetime(df['closingdate'])
    df['approval_year'] = df['boardapprovaldate'].dt.year

    # line 106-108: drop rows without a PID first / last date
    first, last = {
        'plain': ('project_information_document_first_date', 'project_information_document_last_date'),
        'any':   ('pid_any_first_date', 'pid_any_last_date'),
    }[pid]
    df = df[df[first].notna() & df[last].notna()].copy()
    steps.append((f'has PID date ({pid})', len(df)))

    # line 170-207: durations, kept only for rows with a sector and any duration,
    # then the 99th-percentile / negative cap. Rows outside dur_df get NA outcomes.
    df['pid_date'] = pd.to_datetime(df[first])
    d1 = _days(df['boardapprovaldate'], df['pid_date'])
    d2 = _days(df['closingdate'], df['boardapprovaldate'])
    d3 = _days(df['closingdate'], df['pid_date'])
    in_dur = df['sector_1_name'].notna() & (d1.notna() | d2.notna() | d3.notna())
    for name, d in (('d1', d1), ('d2', d2), ('d3', d3)):
        df[name] = np.nan
        df.loc[in_dur, name] = _cap_outliers(d[in_dur])

    # line 270-276: wb_iso3. R falls back to countrycode() on the name; the only
    # rows without iso3 here are regional groupings ("Africa", "OECS Countries"),
    # which countrycode() does not resolve either.
    df['wb_iso3'] = df['iso3']

    # line 370-375: country known, approval year inside 2000-2021
    df = df[df['wb_iso3'].notna() & df['approval_year'].between(YEAR_MIN, YEAR_MAX)].copy()
    steps.append((f'country known, approved {YEAR_MIN}-{YEAR_MAX}', len(df)))

    # line 376-456: derived variables
    df['log_prep_time'] = _log1p_r(df['d1'])
    df['log_impl_time'] = _log1p_r(df['d2'])
    df['log_total_time'] = _log1p_r(df['d3'])
    df['log_totalamt'] = _log1p_r(df['totalamt'] / 1e6)
    df['is_infra'] = df['sector_1_is_infra']

    cat = df['envassesmentcategorycode']
    if env == 'combined':
        esf = df['esrc_ovrl_risk_rate'].map({'H': 'A', 'S': 'A', 'M': 'B', 'L': 'C'})
        cat = cat.where(cat.isin(['A', 'B', 'C']), esf)
    df['env_risk_num'] = cat.map({'A': 3, 'B': 2, 'C': 1}).astype(float)

    df['log_gdp'] = _log1p_r(df['NY.GDP.MKTP.KD'])
    df['log_pop'] = _log1p_r(df['SP.POP.TOTL'])
    df['gdp_growth'] = df['NY.GDP.MKTP.KD.ZG']
    df['resource_rents'] = df['NY.GDP.TOTL.RT.ZS']
    df['dac_oda_log'] = _log1p_r(df['dac_oda_received'].fillna(0))
    df['fdi_pct_gdp'] = df['BX.KLT.DINV.WD.GD.ZS']
    df['ext_debt_gni'] = df['DT.DOD.DECT.GN.ZS']
    df['inflation'] = df['FP.CPI.TOTL.ZG']
    df['trade_pct_gdp'] = df['trade_pct_gdp'] if (trade == 'filled' and 'trade_pct_gdp' in df) \
        else df['NE.TRD.GNFS.ZS']
    df['ideal_pt_chn'] = df['ideal_point_distance_chn']
    df['ideal_pt_usa'] = df['ideal_point_distance_usa']
    df['china_exp_pct'] = df['china_export_pct_gdp']
    df['log_oil_prod'] = _log1p_r(df['oil_prod'].fillna(0))
    df['log_gas_prod'] = _log1p_r(df['gas_prod'].fillna(0))
    df['wgi_ge'] = df['GOV_WGI_GE.EST']
    df['wgi_pv'] = df['GOV_WGI_PV.EST']
    df['dsa_*'] = df['dsa'].notna().astype(int)              # placeholder: never NA
    df['sp_rating_num'] = df['sp_rating'].map(SP_MAP).fillna(0)
    df['log_lendprojectcost'] = _log1p_r(df['lendprojectcost'].fillna(0) / 1e6)
    df['log_china_fdi_*'] = 0.0

    # line 457: commitment and primary-sector flag present
    df = df[df['log_totalamt'].notna() & df['is_infra'].notna()].copy()
    steps.append(('has totalamt and sector_1_is_infra', len(df)))
    return df


def model_sample(reg: pd.DataFrame, outcome: str = 'prep', controls=None) -> pd.DataFrame:
    """Rows fixest would actually estimate on: outcome + env present (line 536-563),
    then list-wise deletion over every control that can be NA."""
    controls = DROP_CONTROLS if controls is None else controls
    y = OUTCOMES[outcome]
    keep = reg[y].notna() & reg['env_risk_num'].notna()
    keep &= reg[controls].notna().all(axis=1)
    return reg[keep]


def attrition(reg: pd.DataFrame, outcome: str = 'prep') -> pd.DataFrame:
    """For each drop-control, among rows that pass the outcome/env filter:
      n_null      rows where it is null
      only_null   rows where it is the ONLY null control (fixing it alone
                  returns these rows to the regression)"""
    y = OUTCOMES[outcome]
    base = reg[reg[y].notna() & reg['env_risk_num'].notna()]
    nulls = base[DROP_CONTROLS].isna()
    n_null_ctrls = nulls.sum(axis=1)
    rows = []
    for c in DROP_CONTROLS:
        rows.append({'control': c, 'source_column': CONTROLS[c][0],
                     'n_null': int(nulls[c].sum()),
                     'pct_null': nulls[c].mean() * 100,
                     'only_null': int((nulls[c] & (n_null_ctrls == 1)).sum())})
    out = pd.DataFrame(rows).sort_values('n_null', ascending=False)
    out.attrs['rows_before_listwise'] = len(base)
    out.attrs['rows_after_listwise'] = int((n_null_ctrls == 0).sum())
    return out


def waterfall(raw: pd.DataFrame, outcome: str = 'prep', **kw) -> pd.DataFrame:
    """Row counts after each R filter, ending with the fixest estimation sample."""
    log = []
    reg = build_reg_df(raw, log=log, **kw)
    y = OUTCOMES[outcome]
    s = reg[reg[y].notna()]
    log.append((f'{y} present (after 1% cap)', len(s)))
    s = s[s['env_risk_num'].notna()]
    log.append(('env category A/B/C', len(s)))
    s = s[s[DROP_CONTROLS].notna().all(axis=1)]
    log.append(('no null control (fixest list-wise)', len(s)))
    return pd.DataFrame(log, columns=['step', 'rows'])
