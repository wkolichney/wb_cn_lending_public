# Deliverable 2: non-statistical cleaning / null handling of the regression file.
# Scope and null rules: ../note.md. Read it first.
# Skeleton only: section headers, you write the code.

# ---- 0. packages + paths -------------------------------------------------------------
# readxl, writexl (or openxlsx), dplyr
# IN_FILE  <- ".../dataset/export/project_document_regression#.xlsx"
# OUT_FILE <- ".../dataset/export/project_document_regression#_clean.xlsx"


# ---- 1. read ---------------------------------------------------------------------------
# keep n_in <- nrow(df) for the check in step 5


# ---- 2. types --------------------------------------------------------------------------
# dates, numerics, factors (dsa, env category)
# check: no column became all-NA from a bad conversion


# ---- 3. null report: before ----------------------------------------------------------
# one row per column: n_null


# ---- 4. null handling (ONLY the rows of the table in note.md) -----------------------
# conflict columns -> 0
# dac_oda          -> 0   (open question: only for non-eligible countries?)
# everything else  -> leave NA


# ---- 5. checks ---------------------------------------------------------------------------
# stopifnot(nrow(df) == n_in)      # no silent drops, ever
# null report: after; only the columns from step 4 may change


# ---- 6. write ----------------------------------------------------------------------------
