import os
from dotenv import load_dotenv
load_dotenv()


# --- API settings ---
# Endpoint only. The query parameters are built in code, so don't put "rows=" etc. here.
BASE_URL = "https://search.worldbank.org/api/v3/wds"
TIMEOUT = 30        # seconds per request
PAGE_SIZE = 500     # max rows per request (the API caps how many rows one call returns)
DEFAULT_PARAMS = {"format": "json"}
NUM = None          # int: only the first NUM projects (quick test run); None: all

# --- API retries (the API throws 503s now and then) ---
RETRIES = 5                              # retries per request before a project is skipped
BACKOFF = 2                              # seconds; waits 2, 4, 8, 16, 32 between retries
RETRY_STATUS = (429, 500, 502, 503, 504)
MAX_SKIPPED = 0     # projects allowed to still fail after retries; more than this stops the run
                    # (rerun: the cache keeps what was fetched and only the skipped ones are retried)

### SQL column name -> API field name ###
FIELDS = {
    "doc_id": "id",
    "doc_name": "display_title",
    "doc_type": "docty",
    "maj_doc_type": "majdocty",
    "doc_date": "docdt",
    "project_id": "projectid",
    "pdfurl": "pdfurl",
    "txturl": "txturl",
    "url": "url",
    "abstract": "abstracts",
}

######## which database ########
# "test" -> SQL_CON_TEST (wb_proj_doc_draft) | "real" -> SQL_CON (wb_proj_doc)
DB_TARGET = "real"
SQL_CON = os.getenv({"test": "SQL_CON_TEST", "real": "SQL_CON"}[DB_TARGET])


######## coder/local machine specific ########
ROOT_PATH = "C:/Users/wkolichn/global_china_initiative/wb_cn_lending/"

######## fetch cache ########
# The full fetch takes hours, so step 2 saves its raw result here (every CHECKPOINT_EVERY
# projects). A crash in a later step, or mid-fetch, no longer costs a refetch.
# _cache/ folders are gitignored.
FETCH_CACHE = ROOT_PATH + "dataset/import/api/_cache/wds_documents_raw.pkl"
CHECKPOINT_EVERY = 1000   # projects between cache saves (also a progress line)
REFETCH = False           # True: ignore the cache and call the API for every project again


######## SQL columns, per table, in insert order (parent -> child) ########
SQL_COL = {
    'document': ['doc_id', 'doc_name',
                'doc_type', 'maj_doc_type', 'doc_date',
                'pdfurl', 'txturl', 'url', 'abstract'
                ],
    'project_document': ['doc_id', 'project_id']
}

######## SQL SPECIFIC ########
INSERT_OPTION = {
    "if_exists": 'append',
    'index': False,
    'chunksize': 5000,   # ~450k rows; send them in batches, not one giant statement
}

PROJECT_TABLE = {
    "table": 'project',
    'project_id_col': 'project_id'
}

######## validation ########
PROJECT_ID_PATTERN = r"P\d{6}"   # WB project ids look like P123456
EARLIEST_DOC_DATE = "1944-01-01"  # the World Bank was founded in 1944
# Dates after today are kept but printed as a warning, not an error
# (the 12/10 run stopped on one dated 2026-12-31; why the API has it is unchecked).
FUTURE_DATE_SLACK_DAYS = 1        # dates are UTC, so allow a day
# The API's "no date" placeholder: Jan 1 of year 1 (e.g. '1-01-01T04:56:02Z'). Becomes NULL.
NULL_DATE_PATTERN = r"0*1-01-01T.*"