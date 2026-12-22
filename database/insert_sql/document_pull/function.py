"""Functions for pulling World Bank documents for a list of project IDs.

Each step has a post_check_ (and a pre_check_ where the step needs something the
previous post_check doesn't already guarantee). Checks raise ValueError with a
readable message; anything that's worth knowing but not wrong is printed.

Settings live in config.py. Wire these together in main.py.
"""
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from sqlalchemy import String, inspect, text
from urllib3.util.retry import Retry

import config


def _check(ok, msg):
    """Stop the pipeline with a readable message (unlike assert, can't be switched off)."""
    if not ok:
        raise ValueError(msg)


def _split_table(table):
    """'schema.table' -> ('schema', 'table'); 'table' -> (None, 'table')."""
    schema, _, name = table.rpartition(".")
    return (schema or None), name


# ---------------------------------------------------------------------------
# 1. Read project ids from the database
# ---------------------------------------------------------------------------

def pre_check_read_project_data(project_table, engine):
    """Table and column exist, so a typo in config gives a clear error, not a SQL one."""
    table, project_id_col = project_table["table"], project_table["project_id_col"]
    schema, name = _split_table(table)
    insp = inspect(engine)
    _check(insp.has_table(name, schema=schema), f"table {table!r} not in the database")
    cols = {c["name"] for c in insp.get_columns(name, schema=schema)}
    _check(project_id_col in cols, f"{table!r} has no column {project_id_col!r}; it has {sorted(cols)}")


def read_project_data(project_table, engine, num=None):
    """
    Read in project ids that will be used to make api calls to wb documents.
    project_table is config.PROJECT_TABLE: {'table': ..., 'project_id_col': ...}.
    If num is given, only the first num ids are returned.
    """
    table, project_id_col = project_table["table"], project_table["project_id_col"]
    df = pd.read_sql(text(f"SELECT {project_id_col} FROM {table}"), con=engine)
    ids = df[project_id_col]
    if num is None:
        return ids.to_list()
    if isinstance(num, int):
        return ids.head(num).to_list()
    raise TypeError(f"num must be an int or None, got {type(num).__name__}")


def post_check_read_project_data(ids, num=None, pattern=None):
    """Got some ids, no nulls or repeats, no more than num, all shaped like P123456."""
    s = pd.Series(ids, dtype=object)
    _check(len(s) > 0, "no project ids read from the database")
    _check(s.notna().all(), "project id list has nulls")
    dups = s[s.duplicated()].unique()
    _check(len(dups) == 0, f"duplicate project ids: {sorted(dups)[:5]}")
    if num is not None:
        _check(len(s) <= num, f"asked for {num} ids, got {len(s)}")
    if pattern:
        bad = s[~s.astype(str).str.fullmatch(pattern)]
        _check(bad.empty, f"project ids not matching {pattern!r}: {bad.head().tolist()}")
    print(f"  {len(s)} project ids")


# ---------------------------------------------------------------------------
# 2. Fetch documents from the API
# ---------------------------------------------------------------------------

RAW_COLUMNS = ["url_project_id", *config.FIELDS]


def make_session():
    """A requests session that retries 429/5xx with growing waits (honours Retry-After).
    raise_on_status=False: after the last retry the error response comes back, so
    raise_for_status gives a readable '503 Server Error ...' instead of a RetryError."""
    retry = Retry(total=config.RETRIES, backoff_factor=config.BACKOFF,
                  status_forcelist=config.RETRY_STATUS, allowed_methods=["GET"],
                  raise_on_status=False)
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def fetch_json(session, params):
    """One GET request -> parsed JSON. Raises if the HTTP status is an error."""
    resp = session.get(config.BASE_URL, params=params, timeout=config.TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def fetch_project_documents(session, project_id):
    """Return every document dict for one project, paging with `os` (offset).

    The first page also tells us `total`, so no separate "how many docs?" call is needed.
    """
    params = {
        **config.DEFAULT_PARAMS,
        "projectid": project_id,
        "fl": ",".join(config.FIELDS.values()),
        "rows": config.PAGE_SIZE,
    }

    docs, offset, total = [], 0, None
    while total is None or offset < total:
        data = fetch_json(session, {**params, "os": offset})
        total = int(data.get("total", 0))
        page = data.get("documents", {})
        page.pop("facets", None)
        if not page:          # safety stop if the API returns an empty page
            break
        docs.extend(page.values())
        offset += config.PAGE_SIZE

    # paging check: did we get everything the API said it has?
    if len(docs) != total:
        print(f"  [warn] {project_id}: API reported {total} documents, fetched {len(docs)}")
    return docs


def parse_document(doc, project_id):
    """Flatten one API document into a row using config.FIELDS."""
    row = {"url_project_id": project_id}
    row.update({col: doc.get(api_field) for col, api_field in config.FIELDS.items()})
    return row


def build_docs_df(session, project_ids):
    """Fetch and flatten documents for each project id into one DataFrame.
    Returns (docs_df, skipped); skipped maps project id -> error, for projects that
    still failed after the session's retries."""
    rows, skipped = [], {}
    for pid in project_ids:
        try:
            docs = fetch_project_documents(session, pid)
        except requests.RequestException as e:   # includes a non-JSON reply
            print(f"  [skip] {pid}: {e}")
            skipped[pid] = str(e)
            continue
        rows.extend(parse_document(d, pid) for d in docs)
    return pd.DataFrame(rows, columns=RAW_COLUMNS), skipped


def _load_cache(path):
    """The saved fetch, or an empty one. Refuses a cache saved with different FIELDS."""
    if not path.exists():
        return {"docs_df": pd.DataFrame(columns=RAW_COLUMNS), "done": set()}
    cache = pd.read_pickle(path)
    _check(list(cache["docs_df"].columns) == RAW_COLUMNS,
           f"FIELDS changed since {path.name} was saved; set REFETCH = True")
    print(f"  cache: {len(cache['done'])} projects already fetched (saved {cache['saved_at']:%Y-%m-%d %H:%M})")
    return cache


def _concat(a, b):
    parts = [d for d in (a, b) if not d.empty]   # pandas warns on concat with empty frames
    return pd.concat(parts, ignore_index=True) if parts else b


def load_or_fetch_docs(project_ids, cache_path, refetch=False):
    """Step 2 with a disk cache, so a crash later (or mid-fetch) doesn't cost hours.

    The cache holds every project fetched successfully so far. Each run fetches only
    projects not in it (new, or skipped last time by an API error), saving every
    CHECKPOINT_EVERY projects, then returns the rows for project_ids.
    The cache never expires: set refetch=True (or delete the file) for fresh API data.
    Returns (docs_df, skipped) like build_docs_df."""
    path = Path(cache_path)
    cache = {"docs_df": pd.DataFrame(columns=RAW_COLUMNS), "done": set()} if refetch else _load_cache(path)
    docs_df, done = cache["docs_df"], set(cache["done"])

    todo = [p for p in project_ids if p not in done]
    skipped = {}
    if todo:
        print(f"  fetching {len(todo)} projects")
        start = time.perf_counter()
        path.parent.mkdir(parents=True, exist_ok=True)
        with make_session() as session:
            for i in range(0, len(todo), config.CHECKPOINT_EVERY):
                chunk = todo[i:i + config.CHECKPOINT_EVERY]
                new_df, chunk_skipped = build_docs_df(session, chunk)
                docs_df = _concat(docs_df, new_df)
                done |= set(chunk) - set(chunk_skipped)
                skipped.update(chunk_skipped)
                pd.to_pickle({"docs_df": docs_df, "done": done, "saved_at": datetime.now()}, path)
                mins = (time.perf_counter() - start) / 60
                print(f"  {i + len(chunk)}/{len(todo)} projects, {len(docs_df)} rows, "
                      f"{len(skipped)} skipped, {mins:.0f} min (cache saved)")

    keep = docs_df["url_project_id"].isin(set(project_ids))
    return docs_df[keep].reset_index(drop=True), skipped


def post_check_build_docs_df(docs_df, project_ids, skipped, max_skipped=0):
    """Few enough projects skipped, something came back, every doc has an id, no doc
    twice in one project (that would mean pages overlapped), only projects we asked for."""
    _check(len(skipped) <= max_skipped,
           f"{len(skipped)} projects still failed after retries (MAX_SKIPPED={max_skipped}): "
           f"{sorted(skipped)[:5]}. Rerun: only these get fetched again.")
    if skipped:
        print(f"  [warn] {len(skipped)} projects skipped (allowed by MAX_SKIPPED): {sorted(skipped)[:5]}")
    _check(not docs_df.empty,
           "API returned no documents for any project; check BASE_URL / DEFAULT_PARAMS / FIELDS")
    _check(docs_df["doc_id"].notna().all(), "some documents came back with no id")

    repeated = docs_df[docs_df.duplicated(["url_project_id", "doc_id"])]
    _check(repeated.empty, f"same document twice within a project (paging overlap?): "
                           f"{repeated[['url_project_id', 'doc_id']].head().values.tolist()}")

    extra = set(docs_df["url_project_id"]) - set(project_ids)
    _check(not extra, f"documents for projects that weren't requested: {sorted(extra)[:5]}")

    # not errors, but worth seeing
    all_null = [c for c in config.FIELDS if docs_df[c].isna().all()]
    if all_null:
        print(f"  [warn] fields empty for every document (renamed in the API?): {all_null}")
    no_docs = set(project_ids) - set(docs_df["url_project_id"]) - set(skipped)
    print(f"  {len(docs_df)} rows, {docs_df['doc_id'].nunique()} unique documents, "
          f"{len(project_ids) - len(no_docs) - len(skipped)}/{len(project_ids)} projects have documents")
    if no_docs:
        print(f"  {len(no_docs)} projects with no documents in the API: {sorted(no_docs)[:5]}")


# ---------------------------------------------------------------------------
# 3. Clean
# ---------------------------------------------------------------------------

def abstract_text(value):
    """The API returns abstracts as {'cdata!': '...'}. Pull out the text;
    anything missing or blank becomes None so it goes in as SQL NULL."""
    if isinstance(value, dict):
        value = value.get("cdata!")
    if isinstance(value, str) and value.strip():
        return value
    return None


def pre_check_clean_documents(docs_df):
    """Abstracts are still shaped the way abstract_text expects. If the API changes
    the dict key, abstract_text would quietly turn every abstract into NULL."""
    abstract = docs_df["abstract"].dropna()
    odd_types = {type(v).__name__ for v in abstract if not isinstance(v, (dict, str))}
    _check(not odd_types, f"abstract has unexpected types: {odd_types}")
    wrong_key = [sorted(v) for v in abstract if isinstance(v, dict) and "cdata!" not in v]
    _check(not wrong_key, f"abstract dicts without a 'cdata!' key, e.g. keys {wrong_key[:3]}")

    # document.doc_id is INT, and the API sends it as text ('1554264'). Left as text,
    # the "already in the db?" check before insert compares text to int and never matches.
    ids = docs_df["doc_id"].astype(str)
    not_digits = ids[~ids.str.fullmatch(r"\d+")]
    _check(not_digits.empty, f"doc_id values that aren't whole numbers: {not_digits.unique()[:5].tolist()}")
    biggest = max(map(int, ids.unique()))
    _check(biggest <= 2_147_483_647, f"doc_id {biggest} is too big for SQL INT; use BIGINT")


def is_null_date(raw_dates, null_date_pattern=None):
    """True where the raw date is missing, blank, or the API's 'no date' placeholder."""
    as_text = raw_dates.astype(str).str.strip()
    missing = raw_dates.isna() | as_text.eq("")
    if null_date_pattern:
        missing |= as_text.str.fullmatch(null_date_pattern)
    return missing


def clean_documents(docs_df, null_date_pattern=None):
    """Return a cleaned copy of docs_df: doc_id as int, abstract text pulled out,
    doc_date as a date. Placeholder dates matching null_date_pattern become NULL on purpose."""
    df = docs_df.copy()
    df["doc_id"] = df["doc_id"].astype("int64")
    df["abstract"] = df["abstract"].map(abstract_text)
    raw_date = df["doc_date"].mask(is_null_date(df["doc_date"], null_date_pattern))
    df["doc_date"] = pd.to_datetime(raw_date, utc=True, errors="coerce").dt.date
    return df


def post_check_clean_documents(docs_df, clean_df, earliest=None, null_date_pattern=None,
                               future_slack_days=1):
    """Same rows; abstracts are text or NULL; no date was lost to a parse failure
    (errors='coerce' would otherwise hide it); no date before `earliest`.
    Dates in the future are kept and only printed: they may be real (unchecked)."""
    _check(len(clean_df) == len(docs_df), f"cleaning changed row count: {len(docs_df)} -> {len(clean_df)}")
    _check(clean_df["doc_id"].dtype == "int64", f"doc_id is {clean_df['doc_id'].dtype}, expected int64")

    ok_abstract = clean_df["abstract"].isna() | clean_df["abstract"].map(lambda v: isinstance(v, str))
    _check(ok_abstract.all(), "abstract still has non-text values after cleaning")

    raw = docs_df["doc_date"]
    was_missing = is_null_date(raw, null_date_pattern)
    placeholders = was_missing & raw.notna() & raw.astype(str).str.strip().ne("")
    if placeholders.any():
        print(f"  doc_date: {placeholders.sum()} placeholder dates set to NULL, "
              f"e.g. {raw[placeholders].unique()[:3].tolist()}")
    unparsed = clean_df["doc_date"].isna() & ~was_missing
    _check(not unparsed.any(), f"doc_date values that didn't parse: {raw[unparsed].unique()[:5].tolist()}")

    dates = clean_df["doc_date"].dropna()
    if not dates.empty:
        latest = date.today() + timedelta(days=future_slack_days)
        future = dates > latest
        if future.any():
            examples = clean_df.loc[future[future].index, ["doc_id", "doc_date"]].astype(str)
            print(f"  [warn] {future.sum()} doc_date values after {latest}, kept as-is "
                  f"(doc_id, date): {examples.head(5).values.tolist()}")
        if earliest:
            earliest = pd.to_datetime(earliest).date()
            _check(dates.min() >= earliest, f"doc_date before {earliest}: {dates.min()}")

    print(f"  abstracts: {clean_df['abstract'].isna().sum()} empty of {len(clean_df)}; "
          f"doc_date: {clean_df['doc_date'].isna().sum()} empty")


# ---------------------------------------------------------------------------
# 4. Shape into SQL tables
# ---------------------------------------------------------------------------

def build_document_table(docs_df):
    """One row per document. A document linked to several projects shows up
    once per project in docs_df, so keep only the first."""
    return docs_df[config.SQL_COL["document"]].drop_duplicates("doc_id")


def build_project_document_table(docs_df):
    """Many-to-many link: which documents belong to which project."""
    link = docs_df[["url_project_id", "doc_id"]].rename(columns={"url_project_id": "project_id"})
    return link[config.SQL_COL["project_document"]].drop_duplicates()


TABLE_BUILDERS = {
    "document": build_document_table,
    "project_document": build_project_document_table,
}


def pre_check_build_sql_tables(clean_df):
    """Every table in SQL_COL has a builder, and every column it asks for exists."""
    unknown = set(config.SQL_COL) - set(TABLE_BUILDERS)
    _check(not unknown, f"SQL_COL has tables with no builder function: {unknown}")
    available = set(clean_df.columns) | {"project_id"}   # project_id comes from url_project_id
    for table, cols in config.SQL_COL.items():
        missing = set(cols) - available
        _check(not missing, f"SQL_COL['{table}'] asks for columns not in the data: {missing}")


def build_sql_tables(docs_df):
    """All tables keyed by SQL table name, in the insert order of config.SQL_COL."""
    return {table: TABLE_BUILDERS[table](docs_df) for table in config.SQL_COL}


def post_check_build_sql_tables(clean_df, tables):
    """Tables match SQL_COL; document has one row per doc_id; the link table has
    one row per (project, doc) and only points at documents being inserted."""
    _check(list(tables) == list(config.SQL_COL), f"table order {list(tables)} != SQL_COL order")
    for table, df in tables.items():
        _check(list(df.columns) == config.SQL_COL[table], f"{table} columns don't match SQL_COL")

    doc, link = tables["document"], tables["project_document"]
    _check(doc["doc_id"].notna().all() and doc["doc_id"].is_unique, "document.doc_id has nulls or duplicates")
    _check(len(doc) == clean_df["doc_id"].nunique(),
           f"document has {len(doc)} rows but there are {clean_df['doc_id'].nunique()} unique documents")

    _check(link.notna().all().all(), "project_document has nulls")
    _check(not link.duplicated().any(), "project_document has duplicate (doc_id, project_id) pairs")
    expected_links = len(clean_df[["url_project_id", "doc_id"]].drop_duplicates())
    _check(len(link) == expected_links, f"project_document has {len(link)} rows, expected {expected_links}")
    orphans = set(link["doc_id"]) - set(doc["doc_id"])
    _check(not orphans, f"project_document points at documents not in document: {sorted(orphans)[:5]}")

    # not errors, but worth seeing
    doc_cols = config.SQL_COL["document"]
    versions = clean_df[doc_cols].astype(str).drop_duplicates()
    differ = versions.loc[versions["doc_id"].duplicated(), "doc_id"].unique()
    if len(differ):
        print(f"  [warn] same doc_id with different details across projects (kept the first): "
              f"{sorted(differ)[:5]}")
    saved = {c for cols in config.SQL_COL.values() for c in cols}
    not_saved = [c for c in config.FIELDS if c not in saved]
    if not_saved:
        print(f"  fetched but not saved to any table: {not_saved}")
    for table, df in tables.items():
        print(f"  {table}: {len(df)} rows ready")


# ---------------------------------------------------------------------------
# 5. Insert
# ---------------------------------------------------------------------------

def _count(con, table):
    return con.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()


def pre_check_sql_insert(engine, tables, project_table=None):
    """Catch problems here instead of as a database error:
    - tables and columns exist (so to_sql can't invent a table)
    - NOT NULL columns have no nulls; text fits in VARCHAR(n)
    - every project_id exists in the project table (foreign key)
    - nothing is already in the db (if_exists='append' would insert it twice)
    Returns the row counts before the insert, for post_check_sql_insert."""
    insp = inspect(engine)
    missing = set(tables) - set(insp.get_table_names())
    _check(not missing, f"tables not in db, run the CREATE scripts first: {missing}")

    for table, df in tables.items():
        db_cols = {c["name"]: c for c in insp.get_columns(table)}
        extra = set(df.columns) - set(db_cols)
        _check(not extra, f"{table}: columns not in the db table: {extra}")
        # a dict/list left in a cell (the API nests some fields) fails mid-insert otherwise
        for name in df.columns[df.dtypes == object]:
            odd = {type(v).__name__ for v in df[name].dropna() if not isinstance(v, (str, date))}
            _check(not odd, f"{table}.{name} has values SQL can't take: {odd}")
        for name, col in db_cols.items():
            if name not in df.columns:
                continue
            if not col["nullable"] and col.get("autoincrement") is not True:
                _check(df[name].notna().all(), f"{table}.{name} is NOT NULL in the db but has nulls")
            length = getattr(col["type"], "length", None)
            if isinstance(col["type"], String) and length:
                vals = df[name].dropna().astype(str)
                too_long = vals[vals.str.len() > length]
                _check(too_long.empty, f"{table}.{name} is VARCHAR({length}) but {len(too_long)} values "
                                       f"are longer, e.g. {too_long.str[:40].head(3).tolist()}")

    with engine.connect() as con:
        if project_table:
            col, tbl = project_table["project_id_col"], project_table["table"]
            known = set(pd.read_sql(text(f"SELECT {col} FROM {tbl}"), con)[col])
            unknown = set(tables["project_document"]["project_id"]) - known
            _check(not unknown, f"project_document.project_id not in {tbl}: {sorted(unknown)[:5]}")

        # plain Python sets of ints/tuples: works when the db table is empty too
        # (pd.merge on an empty object column vs int64 can raise)
        in_db = {r[0] for r in con.execute(text("SELECT doc_id FROM document"))}
        again = set(tables["document"]["doc_id"].tolist()) & in_db
        _check(not again, f"{len(again)} documents are already in the db (a rerun?), "
                          f"e.g. {sorted(again)[:5]}")

        link_db = {tuple(r) for r in con.execute(text("SELECT doc_id, project_id FROM project_document"))}
        link = tables["project_document"]
        link_again = set(zip(link["doc_id"].tolist(), link["project_id"].tolist())) & link_db
        _check(not link_again, f"{len(link_again)} project_document links are already in the db, "
                               f"e.g. {sorted(link_again)[:3]}")

        return {table: _count(con, table) for table in tables}


def insert_tables(tables, engine):
    """Insert each table in order, all in one transaction: if any insert fails,
    none of them are kept, so you never end up with documents but no links."""
    with engine.begin() as conn:
        for table, df in tables.items():
            df.to_sql(table, con=conn, **config.INSERT_OPTION)


def post_check_sql_insert(engine, tables, counts_before):
    """Each table grew by exactly the number of rows sent."""
    with engine.connect() as con:
        for table, df in tables.items():
            added = _count(con, table) - counts_before[table]
            _check(added == len(df), f"{table}: sent {len(df)} rows, db gained {added}")
            print(f"  {table}: +{added} rows")