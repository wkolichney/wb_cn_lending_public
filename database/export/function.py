import pandas as pd
from sqlalchemy import bindparam, text


def _check(ok, msg):
    """Stop the pipeline with a readable message (unlike assert, can't be switched off)."""
    if not ok:
        raise ValueError(msg)


def _unique_key(df, key, name):
    dups = df.duplicated(key).sum()
    _check(dups == 0, f"{name}: {dups} duplicate {key}")


def _nonnull(df):
    return df.notna().sum()


######## 0. read ########
def read_all(engine, c):
    """Every SQL pull, in one place. Returns a dict of DataFrames."""
    docs_sql = text(c.DOCS_SQL).bindparams(bindparam("doc_types", expanding=True))
    with engine.connect() as con:
        out = {
            'project': pd.read_sql(c.PROJECT_SQL, con),
            'sector':  pd.read_sql(c.SECTOR_SQL, con),
            'docs':    pd.read_sql(docs_sql, con, params={"doc_types": list(c.DOC_SHORT)}),
            'wb':      pd.read_sql(c.WB_SQL, con),
            'un':      pd.read_sql(c.UN_SQL, con),
            'steel':   pd.read_sql(c.STEEL_SQL, con),
        }
        for name, sql in c.CY_SQL.items():
            out[name] = pd.read_sql(sql, con)
    return out


def post_check_read(raw, c):
    """Keys unique at each source's grain; no doc_type or WB code we don't have a short name for."""
    _unique_key(raw['project'], ['project_id'], 'project')
    _unique_key(raw['sector'], ['project_id', 'major_sector_name'], 'sector')
    _unique_key(raw['steel'], ['year'], 'steel')
    for name in c.CY_SQL:
        _unique_key(raw[name], c.CY_KEY, name)
    _unique_key(raw['wb'], c.CY_KEY + ['indicator_code'], 'wb_indicator')
    _unique_key(raw['un'], c.CY_KEY + ['counterpart'], 'un_voting')

    extra = set(raw['docs']['doc_type']) - set(c.DOC_SHORT)
    _check(not extra, f"doc_type not in DOC_SHORT: {extra}")
    extra = set(raw['wb']['indicator_code']) - set(c.WB_SHORT)
    _check(not extra, f"WB code not in WB_SHORT: {extra}")
    _check(raw['wb']['value'].notna().all(), "wb_indicator_value has NULL values")
    for name, df in raw.items():
        print(f"  {name:8} {df.shape}")


######## 1. documents: long -> one row per project ########
def _pivot_docs(docs, when, doc_field):
    """One row per project; columns like pad_first_date."""
    wide = docs.pivot(index='project_id', columns='doc_short', values=list(doc_field))
    wide.columns = [f"{doc}_{when}_{doc_field[field]}" for field, doc in wide.columns]
    return wide.reset_index()


def docs_wide(docs, doc_short, pid_types, doc_field):
    """First/last doc of each type, then pid_any_* = earliest/latest start document of any PID type."""
    docs = docs.assign(doc_short=docs['doc_type'].map(doc_short))
    first = _pivot_docs(docs[docs['rn_first'] == 1], 'first', doc_field)
    last = _pivot_docs(docs[docs['rn_last'] == 1], 'last', doc_field)
    wide = first.merge(last, on='project_id', how='outer')

    # doc ids back to integers (NaN made them float)
    id_cols = [col for col in wide.columns if col.endswith('_id') and col != 'project_id']
    wide[id_cols] = wide[id_cols].astype('Int64')

    pid_docs = (docs[docs['doc_type'].isin(pid_types)]
                [['project_id', 'doc_short', 'doc_id', 'doc_name', 'doc_date']]
                .sort_values(['project_id', 'doc_date', 'doc_id']))
    for which in ['first', 'last']:
        pick = (pid_docs.drop_duplicates('project_id', keep=which)
                .rename(columns={'doc_short': f'pid_any_{which}_type',
                                 'doc_id':    f'pid_any_{which}_id',
                                 'doc_name':  f'pid_any_{which}_name',
                                 'doc_date':  f'pid_any_{which}_date'}))
        wide = wide.merge(pick, on='project_id', how='left')
    return wide


def post_check_docs_wide(docs, wide, doc_short, pid_types, doc_field):
    """One row per project with a dated doc; every first/last doc landed in exactly one cell."""
    _unique_key(wide, ['project_id'], 'docs_wide')
    _check(len(wide) == docs['project_id'].nunique(),
           f"docs_wide has {len(wide)} projects, docs has {docs['project_id'].nunique()}")
    n_cols = 1 + len(doc_short) * len(doc_field) * 2 + 4 * 2
    _check(wide.shape[1] == n_cols, f"docs_wide has {wide.shape[1]} columns, expected {n_cols}")
    for when in ['first', 'last']:
        n_docs = (docs[f'rn_{when}'] == 1).sum()
        n_cells = wide[[f"{s}_{when}_id" for s in doc_short.values()]].notna().sum().sum()
        _check(n_docs == n_cells, f"{when}: {n_docs} docs but {n_cells} filled id cells")
    n_pid = docs.loc[docs['doc_type'].isin(pid_types), 'project_id'].nunique()
    _check(wide['pid_any_first_date'].notna().sum() == n_pid,
           f"pid_any_first_date filled for {wide['pid_any_first_date'].notna().sum()}, {n_pid} projects have a PID")
    print(f"  {len(wide)} projects, {wide.shape[1]} cols; pid_any_first_date {n_pid}; "
          f"type {wide['pid_any_first_type'].value_counts().to_dict()}")


######## 2. sectors: long -> one row per project ########
def sector_wide(sector, sector_field):
    sector = sector.assign(infra_pct=sector['major_sector_percent'] * sector['is_infra'])
    wide = sector.pivot(index='project_id', columns='sector_rank', values=list(sector_field))
    wide.columns = [f"sector_{rank}_{sector_field[field]}" for field, rank in wide.columns]
    totals = (sector.groupby('project_id')
              .agg(sector_total_pct=('major_sector_percent', 'sum'),
                   total_infra_pct=('infra_pct', 'sum')))
    return wide.join(totals).reset_index()


def post_check_sector_wide(sector, wide):
    _unique_key(wide, ['project_id'], 'sector_wide')
    _check(len(wide) == sector['project_id'].nunique(), "sector_wide lost or added projects")
    n_cells = wide.filter(regex=r'^sector_\d+_name$').notna().sum().sum()
    _check(n_cells == len(sector), f"{len(sector)} project-sector rows but {n_cells} name cells")
    _check(abs(wide['sector_total_pct'].sum() - sector['major_sector_percent'].sum()) < 1e-6,
           "sector_total_pct does not add back to the SQL shares")
    print(f"  {len(wide)} projects, max rank {sector['sector_rank'].max()}")


######## 3. project base: project + sectors + docs + approval_year ########
def merge_check(base, other, key, name, **kw):
    """Left merge that must keep every row and leave the base's non-null counts alone."""
    out = base.merge(other, on=key, how='left', **kw)
    _check(len(out) == len(base), f"{name}: {len(base)} -> {len(out)} rows")
    clash = [col for col in out.columns if col.endswith(('_x', '_y'))]
    _check(not clash, f"{name}: column name clash {clash}")
    _check((_nonnull(out[base.columns]) == _nonnull(base)).all(), f"{name}: base columns changed")
    new = [col for col in other.columns if col not in key]
    print(f"  + {name}: {len(out)} rows, {out.shape[1]} cols; "
          f"rows with any {name} value: {out[new].notna().any(axis=1).sum()}")
    return out


def add_approval_year(df):
    out = df.assign(approval_year=pd.to_datetime(df['boardapprovaldate']).dt.year.astype('Int64'))
    _check(out['approval_year'].notna().sum() == out['boardapprovaldate'].notna().sum(),
           "approval_year missing where boardapprovaldate is not")
    return out


######## 4. country-year controls ########
def wb_wide(wb, wb_short):
    wide = (wb.pivot(index=['iso3', 'year'], columns='indicator_code', values='value')
            .rename(columns=wb_short)
            .rename_axis(columns=None)
            .reset_index())
    n_vals = wide.drop(columns=['iso3', 'year']).notna().sum().sum()
    _check(n_vals == len(wb), f"WB pivot kept {n_vals} of {len(wb)} values")
    return wide


def un_wide(un, un_field):
    wide = un.pivot(index=['iso3', 'year'], columns='counterpart', values=list(un_field))
    wide.columns = [f"{un_field[field]}_{cp.lower()}" for field, cp in wide.columns]
    wide = wide.reset_index()
    n_in = un[list(un_field)].notna().sum().sum()
    n_vals = wide.drop(columns=['iso3', 'year']).notna().sum().sum()
    _check(n_vals == n_in, f"UN pivot kept {n_vals} of {n_in} values")
    return wide


def ctrl_cy(sources, key):
    """Outer merge: one row per (iso3, year) found in ANY source. Nothing filled."""
    out = None
    for name, df in sources.items():
        _unique_key(df, key, name)
        out = df if out is None else out.merge(df, on=key, how='outer')
    return out


def post_check_ctrl_cy(sources, out, key):
    all_keys = pd.concat([df[key] for df in sources.values()]).drop_duplicates()
    _check(len(out) == len(all_keys), f"ctrl_cy has {len(out)} rows, {len(all_keys)} distinct keys")
    _unique_key(out, key, 'ctrl_cy')
    clash = [col for col in out.columns if col.endswith(('_x', '_y'))]
    _check(not clash, f"ctrl_cy column name clash {clash}")
    for name, df in sources.items():
        cols = df.columns.drop(key)
        _check((_nonnull(out[cols]) == _nonnull(df[cols])).all(), f"ctrl_cy: {name} values changed")
    print(f"  {out.shape}, {out['iso3'].nunique()} countries, {out['year'].min()}-{out['year'].max()}")


######## 5. write ########
def write_xlsx(sheets, out_path):
    """Write, then read back the way R will and check shape and non-null counts per sheet."""
    _check(not out_path.exists(), f"{out_path.name} already exists: delete it on purpose or pass --out")
    with pd.ExcelWriter(out_path) as writer:
        for sheet, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet, index=False)
    back = read_xlsx(out_path)
    for sheet, df in sheets.items():
        _check(back[sheet].shape == df.shape, f"{sheet}: wrote {df.shape}, read back {back[sheet].shape}")
        lost = _nonnull(df).values - _nonnull(back[sheet]).values
        _check((lost == 0).all(), f"{sheet}: non-null counts changed on read-back")
        print(f"  {sheet}: {back[sheet].shape} read back OK")
    return back


def read_xlsx(path):
    return pd.read_excel(path, sheet_name=None, keep_default_na=False, na_values=[''])


def compare_to(back, frozen_path):
    """Cell-by-cell compare with an earlier export. Prints differences; doesn't stop."""
    old = read_xlsx(frozen_path)
    for sheet, df in back.items():
        o = old.get(sheet)
        if o is None:
            print(f"  {sheet}: not in {frozen_path}")
            continue
        if list(o.columns) != list(df.columns) or o.shape != df.shape:
            print(f"  {sheet}: shape/columns differ {o.shape} vs {df.shape}")
            continue
        diff = ~((o == df) | (o.isna() & df.isna()))
        n = int(diff.values.sum())
        print(f"  {sheet}: {'identical' if n == 0 else f'{n} cells differ'}")
        if n:
            print(diff.sum()[diff.sum() > 0].head(10).to_dict())
