"""Pull World Bank documents for each project in the database and insert them.

Run: python main.py
Settings: config.py (which database: DB_TARGET).
"""
from sqlalchemy import create_engine

import config as c
import function as f


def main():
    if c.SQL_CON is None:
        raise ValueError(f"no connection string for DB_TARGET={c.DB_TARGET!r}; check your .env")
    engine = create_engine(c.SQL_CON)
    print(f"database: {c.DB_TARGET}")

    try:
        print("1. read project ids")
        f.pre_check_read_project_data(c.PROJECT_TABLE, engine)
        project_id = f.read_project_data(c.PROJECT_TABLE, engine, c.NUM)
        f.post_check_read_project_data(project_id, c.NUM, c.PROJECT_ID_PATTERN)

        print("2. fetch documents from the API")
        docs_df, skipped = f.load_or_fetch_docs(project_id, c.FETCH_CACHE, c.REFETCH)
        f.post_check_build_docs_df(docs_df, project_id, skipped, c.MAX_SKIPPED)

        print("3. clean documents")
        f.pre_check_clean_documents(docs_df)
        docs_df_clean = f.clean_documents(docs_df, c.NULL_DATE_PATTERN)
        f.post_check_clean_documents(docs_df, docs_df_clean, c.EARLIEST_DOC_DATE,
                                     c.NULL_DATE_PATTERN, c.FUTURE_DATE_SLACK_DAYS)

        print("4. shape into sql tables")
        f.pre_check_build_sql_tables(docs_df_clean)
        tables = f.build_sql_tables(docs_df_clean)
        f.post_check_build_sql_tables(docs_df_clean, tables)

        print("5. insert")
        counts_before = f.pre_check_sql_insert(engine, tables, c.PROJECT_TABLE)
        f.insert_tables(tables, engine)
        f.post_check_sql_insert(engine, tables, counts_before)

        print("done")
        return tables
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()