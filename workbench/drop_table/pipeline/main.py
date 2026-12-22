"""Drop table, import view. Read-only on the database; writes one xlsx.

Run: python workbench/drop_table/pipeline/main.py
Settings: config.py
"""
import os

import pandas as pd

import config as c
import function as f


def main():
    engine = f.read_only_engine(c.SQL_CON)
    print(f"database: {engine.url.database} ({c.DB_TARGET}), read only")

    print("1. import loader configs (their drop rules)")
    names = sorted({v["loader"] for v in c.VARS if v.get("loader")} | {"project_sector", "wb_indicator"})
    loaders = {n: f.load_loader(c.INSERT_DIR, n) for n in names}
    regional = f.post_check_loaders(loaders, c.REGIONAL_FROM_LOADER)

    print("2. projects + scope")
    p = f.read_projects(engine)
    f.post_check_read_projects(p, engine)
    p = f.add_scope(p, c.YEAR_MIN, c.YEAR_MAX, regional)
    f.post_check_scope(p, regional, engine)
    amt = f.q(engine, "SELECT curr_total_commitment t, curr_ibrd_commitment i, idacommamt a FROM project "
                      "WHERE curr_total_commitment IS NOT NULL")
    same = ((amt["t"] - amt["i"].fillna(0) - amt["a"].fillna(0)).abs() < 1).mean()
    print(f"  totalamt mapping: curr_total_commitment == ibrd + ida for {same:.1%} of non-null rows")

    print("3. what each loader started with (raw snapshots, local WB file)")
    countries = set(f.q(engine, "SELECT iso3 FROM country")["iso3"]) - regional
    raws = f.raw_sets(loaders, countries)
    sector_any, sector_kept, as_of = f.sector_rows(loaders, engine, c.WB_PROJ_LOCAL)
    f.post_check_sector_as_of(engine, as_of)

    print("4. one variable at a time: join, null flag, reason")
    for v in c.VARS:
        df = f.read_var(engine, v, c.PID_TYPES)
        if v["kind"] == "cy":
            ck_reg = set(df["iso3"]) & regional
            f.ck(not ck_reg, f"{v['var']}: regional codes in source {ck_reg}")
        n0 = len(p)
        p = f.attach(p, df, v)
        p[f"reason_{v['var']}"] = (f.reason_cy(p, v, loaders, raws) if v["kind"] == "cy"
                                   else f.reason_project(p, v["var"], sector_any, sector_kept))
        f.ck(len(p) == n0, f"{v['var']}: row count changed")
        f.ck(p[f"null_{v['var']}"].isin([0, 1]).all(), f"{v['var']}: flag not 0/1")
        f.ck(p[f"reason_{v['var']}"].notna().eq(p[f"null_{v['var']}"] == 1).all(),
             f"{v['var']}: reason missing for a null (or set on a non-null)")
        sc = p["in_scope"]
        print(f"  {v['var']:<24} null in scope: {p.loc[sc, f'null_{v['var']}'].sum():>5}")

    print("5. first / only reason, waterfalls")
    for m in c.MODELS:
        p[f"first_{m}"], p[f"only_{m}"], p[f"n_null_{m}"] = f.first_and_only(p, c.VARS, m)
    p["reasons"] = f.reason_string(p, c.VARS)
    waterfalls = {m: f.waterfall(p, c.VARS, m) for m in c.MODELS}
    for m, w in waterfalls.items():
        print(f"  {m}: {w['remaining'].iloc[3]} in scope -> {w['remaining'].iloc[-1]} kept")

    print("6. summaries")
    variable = f.summarise_vars(p, c.VARS)
    drops = f.loader_drops(p, c.VARS)
    no_iso = f.no_iso3_names(p, c.WB_PROJ_LOCAL, c.WB_PROJECT_OPTION)
    f.ck(no_iso["projects_in_window"].sum() == (p["in_window"] & ~p["has_iso3"]).sum(), "no-iso3 list doesn't add up")
    print(variable[["var", "any", "source_gap", "loader_rule", "loader_unexplained", "only_prep"]].to_string(index=False))

    print("7. write")
    os.makedirs(os.path.dirname(c.OUT_PATH), exist_ok=True)
    value_cols = [col for col in p.columns if col.startswith(("value_", "reason_"))]
    project = p.drop(columns=value_cols)
    with pd.ExcelWriter(c.OUT_PATH) as xw:
        project.to_excel(xw, sheet_name="project", index=False)
        variable.to_excel(xw, sheet_name="variable", index=False)
        for m, w in waterfalls.items():
            w.to_excel(xw, sheet_name=f"waterfall_{m}", index=False)
        drops.to_excel(xw, sheet_name="loader_drops", index=False)
        no_iso.to_excel(xw, sheet_name="loader_drops_no_iso3", index=False)
        pd.DataFrame(c.NOT_IN_DB).to_excel(xw, sheet_name="not_in_db", index=False)
        pd.DataFrame(c.NEVER_NULL_NOTE).to_excel(xw, sheet_name="never_null", index=False)
    print(f"  wrote {c.OUT_PATH}")
    engine.dispose()
    print("done")
    return p, variable, waterfalls, drops


if __name__ == "__main__":
    main()
