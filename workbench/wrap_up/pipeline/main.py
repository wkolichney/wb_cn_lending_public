"""Regression export (deliverable 1). Read-only on the database; writes one xlsx with
sheets project (project grain + controls on approval_year), ctrl_cy (iso3 x year), steel (year).

Run:  py workbench/wrap_up/pipeline/main.py [out_dir]
      out_dir defaults to config.OUT_DIR (dataset/export/). Refuses to overwrite.
Settings: config.py
"""
import sys
from pathlib import Path

import config as c
import function as f


def main(out_dir):
    engine = f.read_only_engine(c.SQL_CON)
    print(f"database: {engine.url.database} ({c.DB_TARGET}), read only")

    print("1. project (grain: project)")
    project = f.q(engine, c.PROJECT_SQL)
    f.check_grain(project, 'project_id', "project")

    print("2. sectors (grain: project x major sector -> project)")
    sector = f.q(engine, c.SECTOR_SQL)
    f.pre_check_sector(sector)
    sector_flat = f.sector_wide(sector, c.SECTOR_FIELD)

    print("3. documents (grain: project x doc_type x first/last -> project)")
    docs = f.q(engine, c.DOCS_SQL, doc_type=c.DOC_TYPE)
    f.pre_check_docs(docs, c.DOC_SHORT)
    docs = f.add_doc_short(docs, c.DOC_SHORT)
    first_wide = f.pivot_docs(docs, 'rn_first', 'first', c.DOC_FIELD)
    last_wide = f.pivot_docs(docs, 'rn_last', 'last', c.DOC_FIELD)
    docs_wide = f.merge_first_last(first_wide, last_wide)
    docs_wide = f.doc_ids_to_int(docs_wide)
    for which in ['first', 'last']:
        pick = f.pid_any_pick(docs, c.PID_TYPES, which)
        docs_wide = f.merge_checked(docs_wide, pick, 'project_id', 'one_to_one', f"docs + pid_any {which}")

    print("4. project + sectors + docs")
    proj = f.merge_checked(project, sector_flat, 'project_id', 'one_to_one', "project + sectors")
    proj = f.merge_checked(proj, docs_wide, 'project_id', 'one_to_one', "project + docs")
    before = proj
    proj = f.add_approval_year(proj)
    f.post_check_approval_year(before, proj)

    print("5. country-year sources (grain: iso3 x year)")
    wb = f.q(engine, c.WB_SQL)
    f.pre_check_wb(wb, c.WB_SHORT)
    un = f.q(engine, c.UN_SQL)
    sources = {'wb': f.wb_wide(wb, c.WB_SHORT), 'un': f.un_wide(un, c.UN_FIELD)}
    for name, sql in c.CY_SQL.items():
        sources[name] = f.q(engine, sql)

    print("6. ctrl_cy: outer merge of all sources")
    ctrl_cy = f.build_ctrl_cy(sources, c.CY_KEY)

    print("7. project + ctrl_cy on (iso3, approval_year)")
    proj = f.merge_checked(proj, ctrl_cy.rename(columns={'year': 'approval_year'}),
                           ['iso3', 'approval_year'], 'many_to_one', "project + ctrl_cy")

    print("8. steel (grain: year)")
    steel = f.q(engine, c.STEEL_SQL)
    f.check_grain(steel, 'year', "china_steel")
    proj = f.merge_checked(proj, steel.rename(columns={'year': 'approval_year'}),
                           'approval_year', 'many_to_one', "project + steel")

    in_win = proj['approval_year'].between(c.YEAR_MIN, c.YEAR_MAX)
    has_ctrl = proj['gdp_usd'].notna()
    print(f"  info: {has_ctrl.sum()} projects have gdp_usd; {(has_ctrl & in_win).sum()} of "
          f"{in_win.sum()} in {c.YEAR_MIN}-{c.YEAR_MAX} (no filter applied)")

    print("9. write + read back")
    sheets = {'project': proj, 'ctrl_cy': ctrl_cy, 'steel': steel}
    out_path = Path(out_dir) / c.OUT_NAME
    f.write_excel(out_path, sheets)
    back = f.post_check_excel(out_path, sheets, c.READ_BACK_OPTION)

    if c.REF_PATH:
        print(f"10. compare to reference {Path(c.REF_PATH).name}")
        f.compare_to_reference(back, c.REF_PATH, c.READ_BACK_OPTION)
    print("done")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else c.OUT_DIR)
