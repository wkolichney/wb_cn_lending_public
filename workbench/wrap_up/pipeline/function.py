"""Regression export: read (SQL), pivot, merge, write, check.
Every step that builds or changes a DataFrame has a check right after it (main.py)."""
import pandas as pd
from sqlalchemy import bindparam, create_engine, event, text


def _check(ok, msg):
    """Stop the pipeline with a readable message (unlike assert, can't be switched off)."""
    if not ok:
        raise ValueError(f"CHECK FAILED: {msg}")


######## connection (read only) ########

def read_only_engine(sql_con):
    """Every connection is READ ONLY: an INSERT/UPDATE/DELETE fails instead of writing."""
    _check(sql_con, "no connection string; check .env (SQL_CON)")
    engine = create_engine(sql_con)

    @event.listens_for(engine, "connect")
    def _read_only(dbapi_con, _):
        cur = dbapi_con.cursor()
        cur.execute("SET SESSION TRANSACTION READ ONLY")
        cur.close()
    return engine


def q(engine, sql, **params):
    """Run one SELECT (or WITH ... SELECT); list params are expanded for IN :name."""
    _check(sql.lstrip().upper().startswith(("SELECT", "WITH")), f"only SELECT allowed: {sql[:60]}")
    stmt = text(sql)
    for k, v in params.items():
        if isinstance(v, (list, tuple, set)):
            stmt = stmt.bindparams(bindparam(k, expanding=True))
    with engine.connect() as con:
        return pd.read_sql(stmt, con, params=params or None)


######## generic checks ########

def check_grain(df, key, name):
    """key columns have no NULLs and identify one row each."""
    key = [key] if isinstance(key, str) else list(key)
    _check(df[key].notna().all().all(), f"{name}: NULL in key {key}")
    n_dup = df.duplicated(key).sum()
    _check(n_dup == 0, f"{name}: {n_dup} duplicate rows on {key}")
    print(f"  {name}: {len(df)} rows x {df.shape[1]} cols, unique on {key}")


def check_no_suffix(df, name):
    """A column-name clash in a merge shows up as _x / _y."""
    bad = [c for c in df.columns if str(c).endswith(('_x', '_y'))]
    _check(not bad, f"{name}: merge suffix columns {bad}")


def check_values_kept(long_nn, wide, name):
    """Pivot/merge kept every non-null value and invented none: same total non-null count."""
    wide_nn = int(wide.notna().sum().sum())
    _check(wide_nn == long_nn, f"{name}: {long_nn} non-null values in, {wide_nn} out")


def cells_differ(a, b):
    """True where a and b differ; NULL vs NULL counts as equal."""
    return ~((a == b) | (a.isna() & b.isna()))


def merge_checked(left, right, on, validate, name):
    """Left merge. Row count unchanged, left columns' non-null counts unchanged, no _x/_y."""
    _check('_merge' not in left.columns and '_merge' not in right.columns, f"{name}: _merge column exists")
    out = left.merge(right, on=on, how='left', validate=validate, indicator=True)
    matched = int(out['_merge'].eq('both').sum())
    out = out.drop(columns='_merge')
    _check(len(out) == len(left), f"{name}: rows {len(left)} -> {len(out)}")
    check_no_suffix(out, name)
    changed = (out[left.columns].notna().sum() != left.notna().sum())
    _check(not changed.any(), f"{name}: non-null count changed in {list(changed[changed].index)}")
    print(f"  {name}: {len(out)} rows x {out.shape[1]} cols, {matched} rows matched ({validate})")
    return out


######## project grain ########

def add_approval_year(proj):
    out = proj.copy()
    out['approval_year'] = pd.to_datetime(out['boardapprovaldate']).dt.year.astype('Int64')
    return out


def post_check_approval_year(before, after):
    _check(len(after) == len(before), "approval_year: row count changed")
    _check(after['approval_year'].notna().sum() == before['boardapprovaldate'].notna().sum(),
           "approval_year: non-null count != boardapprovaldate non-null count")
    print(f"  approval_year: {after['approval_year'].notna().sum()} non-null")


######## documents ########

def pre_check_docs(docs, doc_short):
    """One first and one last row per project x doc_type; every type has a short name; no NULL dates."""
    for rn in ['rn_first', 'rn_last']:
        check_grain(docs[docs[rn] == 1], ['project_id', 'doc_type'], f"docs {rn}=1")
    _check(docs['doc_type'].isin(list(doc_short)).all(), "docs: doc_type not in DOC_SHORT")
    _check(docs['doc_date'].notna().all(), "docs: NULL doc_date")
    _check(docs['doc_id'].notna().all(), "docs: NULL doc_id")
    check_grain(docs, ['project_id', 'doc_id'], "docs")   # makes the pid_any sort deterministic


def add_doc_short(docs, doc_short):
    out = docs.copy()
    out['doc_short'] = out['doc_type'].map(doc_short)
    _check(out['doc_short'].notna().all(), "a doc_type is missing from DOC_SHORT")
    return out


def pivot_docs(docs, rn, when, doc_field):
    """Rows with rn == 1 -> one row per project, cols like pad_first_date."""
    pick = docs[docs[rn] == 1]
    wide = pick.pivot(index='project_id', columns='doc_short', values=list(doc_field))
    wide.columns = [f"{doc}_{when}_{doc_field[field]}" for field, doc in wide.columns]
    wide = wide.reset_index()
    check_grain(wide, 'project_id', f"docs {when} wide")
    check_values_kept(int(pick[list(doc_field)].notna().sum().sum()), wide.drop(columns='project_id'),
                      f"docs {when} pivot")
    return wide


def merge_first_last(first_wide, last_wide):
    """Outer: a project is kept if it has any first or last doc (both sets have the same projects)."""
    out = first_wide.merge(last_wide, on='project_id', how='outer', validate='one_to_one')
    check_grain(out, 'project_id', "docs wide")
    check_no_suffix(out, "docs wide")
    n_keys = len(set(first_wide['project_id']) | set(last_wide['project_id']))
    _check(len(out) == n_keys, f"docs wide: {len(out)} rows, {n_keys} projects in first|last")
    for part in [first_wide, last_wide]:
        cols = part.columns.drop('project_id')
        _check((out[cols].notna().sum() == part[cols].notna().sum()).all(), "docs wide: values lost")
    return out


def doc_ids_to_int(docs_wide):
    """NaN made doc ids float; back to nullable Int64. Values and NULLs unchanged."""
    out = docs_wide.copy()
    id_cols = [c for c in out.columns if c.endswith('_id') and c != 'project_id']
    out[id_cols] = out[id_cols].astype('Int64')
    _check((out[id_cols].notna().sum() == docs_wide[id_cols].notna().sum()).all(), "id cast: NULLs changed")
    _check(not cells_differ(out[id_cols].astype('float64'), docs_wide[id_cols]).any().any(),
           "id cast: values changed")
    print(f"  {len(id_cols)} id columns -> Int64")
    return out


def pid_any_pick(docs, pid_types, which):
    """Earliest ('first') or latest ('last') document of any PID type, one row per project.
    Picks a document per project (like ROW_NUMBER in SQL); no project is dropped from the export."""
    pid_docs = (docs[docs['doc_type'].isin(pid_types)]
                [['project_id', 'doc_short', 'doc_id', 'doc_name', 'doc_date']]
                .sort_values(['project_id', 'doc_date', 'doc_id']))
    pick = (pid_docs.drop_duplicates('project_id', keep=which)
            .rename(columns={
                'doc_short': f'pid_any_{which}_type',
                'doc_id':    f'pid_any_{which}_id',
                'doc_name':  f'pid_any_{which}_name',
                'doc_date':  f'pid_any_{which}_date',
            }))
    check_grain(pick, 'project_id', f"pid_any {which}")
    _check(len(pick) == pid_docs['project_id'].nunique(), f"pid_any {which}: a project with PID docs was lost")
    return pick


######## sectors ########

def pre_check_sector(sector):
    check_grain(sector, ['project_id', 'major_sector_name'], "sector")
    check_grain(sector, ['project_id', 'sector_rank'], "sector rank")


def sector_wide(sector, sector_field):
    """project x major sector -> one row per project: sector_<rank>_<name|pct|is_infra>, plus totals."""
    s = sector.copy()
    s['infra_pct'] = s['major_sector_percent'] * s['is_infra']
    wide = s.pivot(index='project_id', columns='sector_rank', values=list(sector_field))
    wide.columns = [f"sector_{rank}_{sector_field[field]}" for field, rank in wide.columns]
    wide = wide.reset_index()
    check_values_kept(int(s[list(sector_field)].notna().sum().sum()), wide.drop(columns='project_id'),
                      "sector pivot")

    totals = (s.groupby('project_id')
              .agg(sector_total_pct=('major_sector_percent', 'sum'),
                   total_infra_pct=('infra_pct', 'sum'))
              .reset_index())
    out = merge_checked(wide, totals, 'project_id', 'one_to_one', "sector totals")
    check_grain(out, 'project_id', "sector wide")
    _check(len(out) == s['project_id'].nunique(), "sector wide: project count != projects in sector")
    return out


######## country-year ########

def pre_check_wb(wb, wb_short):
    check_grain(wb, ['iso3', 'year', 'indicator_code'], "wb_indicator_value")
    missing = set(wb['indicator_code']) - set(wb_short)
    _check(not missing, f"codes not in WB_SHORT: {missing}")
    _check(wb['value'].notna().all(), "wb_indicator_value: NULL value")


def wb_wide(wb, wb_short):
    out = (wb.pivot(index=['iso3', 'year'], columns='indicator_code', values='value')
             .rename(columns=wb_short)
             .rename_axis(columns=None)
             .reset_index())
    check_grain(out, ['iso3', 'year'], "wb wide")
    check_values_kept(int(wb['value'].notna().sum()), out.drop(columns=['iso3', 'year']), "wb pivot")
    return out


def un_wide(un, un_field):
    check_grain(un, ['iso3', 'year', 'counterpart'], "un_voting")
    piv = un.pivot(index=['iso3', 'year'], columns='counterpart', values=list(un_field))
    piv.columns = [f"{un_field[field]}_{cp.lower()}" for field, cp in piv.columns]
    out = piv.reset_index()
    check_grain(out, ['iso3', 'year'], "un wide")
    check_values_kept(int(un[list(un_field)].notna().sum().sum()), out.drop(columns=['iso3', 'year']),
                      "un pivot")
    return out


def build_ctrl_cy(sources, key):
    """Outer merge: one row per (iso3, year) found in ANY source; nothing dropped or filled."""
    for name, df in sources.items():
        check_grain(df, key, name)
    ctrl = None
    for name, df in sources.items():
        ctrl = df if ctrl is None else ctrl.merge(df, on=key, how='outer', validate='one_to_one')
        check_no_suffix(ctrl, f"ctrl_cy + {name}")

    all_keys = pd.concat([df[key] for df in sources.values()]).drop_duplicates()
    check_grain(ctrl, key, "ctrl_cy")
    _check(len(ctrl) == len(all_keys), f"ctrl_cy: {len(ctrl)} rows, {len(all_keys)} keys across sources")
    for name, df in sources.items():
        cols = df.columns.drop(key)
        _check((ctrl[cols].notna().sum() == df[cols].notna().sum()).all(), f"ctrl_cy: {name} values changed")
    print(f"  ctrl_cy: every source's non-null counts kept")
    return ctrl


######## write + read back ########

def write_excel(out_path, sheets):
    _check(not out_path.exists(), f"{out_path.name} already exists: delete it on purpose or change OUT_NAME")
    with pd.ExcelWriter(out_path) as writer:
        for sheet, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet, index=False)
    print(f"  wrote {out_path}")


def post_check_excel(out_path, sheets, read_option):
    """What R will see == what was written: sheets, columns, shape, non-null count per column."""
    back = pd.read_excel(out_path, **read_option)
    _check(list(back) == list(sheets), f"sheets {list(back)} != {list(sheets)}")
    for sheet, df in sheets.items():
        b = back[sheet]
        _check(list(b.columns) == [str(c) for c in df.columns], f"{sheet}: column names changed")
        _check(b.shape == df.shape, f"{sheet}: shape {df.shape} -> {b.shape}")
        diff = b.notna().sum().values - df.notna().sum().values
        bad = list(b.columns[diff != 0])
        _check(not bad, f"{sheet}: non-null count changed in {bad}")
        print(f"  {sheet}: {b.shape}, non-null counts match")
    return back


def compare_to_reference(back, ref_path, read_option):
    """Cell for cell against the reference file, both read the way R reads them."""
    ref = pd.read_excel(ref_path, **read_option)
    _check(list(back) == list(ref), f"sheets {list(back)} != reference {list(ref)}")
    for sheet in ref:
        a, b = back[sheet], ref[sheet]
        _check(a.shape == b.shape, f"{sheet}: shape {a.shape} != reference {b.shape}")
        _check(list(a.columns) == list(b.columns), f"{sheet}: columns differ from reference")
        nn = (a.notna().sum() != b.notna().sum())
        _check(not nn.any(), f"{sheet}: non-null counts differ in {list(nn[nn].index)[:10]}")
        neq = cells_differ(a, b)
        n_bad = int(neq.sum().sum())
        bad_cols = list(neq.columns[neq.any()])[:10]
        _check(n_bad == 0, f"{sheet}: {n_bad} cells differ, in e.g. {bad_cols}")
        print(f"  {sheet}: {a.shape} matches reference cell for cell")
