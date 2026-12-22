import importlib.util
import os
import re

import pandas as pd
from sqlalchemy import bindparam, create_engine, event, text


def ck(ok, msg):
    if not ok:
        raise ValueError(f"CHECK FAILED: {msg}")


######## connection (read only) ########

def read_only_engine(sql_con):
    """Every connection is READ ONLY: an INSERT/UPDATE/DELETE fails instead of writing."""
    ck(sql_con, "no connection string; check .env (SQL_CON)")
    engine = create_engine(sql_con)

    @event.listens_for(engine, "connect")
    def _read_only(dbapi_con, _):
        cur = dbapi_con.cursor()
        cur.execute("SET SESSION TRANSACTION READ ONLY")
        cur.close()
    return engine


def q(engine, sql, **params):
    ck(sql.lstrip().upper().startswith("SELECT"), f"only SELECT allowed: {sql[:60]}")
    stmt = text(sql)
    for k, v in params.items():
        if isinstance(v, (list, tuple, set)):
            stmt = stmt.bindparams(bindparam(k, expanding=True))
    with engine.connect() as con:
        return pd.read_sql(stmt, con, params=params)


######## loaders (import their config/function; never run their main) ########

def load_loader(insert_dir, name):
    """Returns (config, function) modules of database/insert_sql/<name>."""
    mods = []
    for part in ("config", "function"):
        path = os.path.join(insert_dir, name, f"{part}.py")
        spec = importlib.util.spec_from_file_location(f"loader_{name}_{part}", path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        mods.append(m)
    return tuple(mods)


def post_check_loaders(loaders, regional_from):
    """Every country-year loader drops the same regional codes, so one list stands for all."""
    ref = set(loaders[regional_from][0].NOT_A_COUNTRY)
    for name, (cfg, _) in loaders.items():
        nac = getattr(cfg, "NOT_A_COUNTRY", None)
        if nac is not None:
            ck(set(nac) == ref, f"{name}.NOT_A_COUNTRY differs from {regional_from}: {set(nac) ^ ref}")
    print(f"  {len(loaders)} loaders imported; regional codes (NOT_A_COUNTRY): {sorted(ref)}")
    return ref


######## projects + scope ########

def read_projects(engine):
    p = q(engine, "SELECT project_id, iso3, boardapprovaldate FROM project")
    p["approval_year"] = pd.to_datetime(p["boardapprovaldate"]).dt.year.astype("Int64")
    return p[["project_id", "iso3", "approval_year"]]


def post_check_read_projects(p, engine):
    ck(p["project_id"].notna().all() and p["project_id"].is_unique, "project_id null or duplicated")
    n_db = q(engine, "SELECT COUNT(*) n FROM project")["n"].iloc[0]
    ck(len(p) == n_db, f"read {len(p)} projects, table has {n_db}")
    print(f"  {len(p)} projects; approval year null: {p['approval_year'].isna().sum()}; iso3 null: {p['iso3'].isna().sum()}")


def add_scope(p, year_min, year_max, regional):
    p = p.copy()
    p["in_window"] = p["approval_year"].between(year_min, year_max).fillna(False).astype(bool)
    p["has_iso3"] = p["iso3"].notna()
    p["not_regional"] = ~p["iso3"].isin(regional)
    p["in_scope"] = p["in_window"] & p["has_iso3"] & p["not_regional"]
    return p


def post_check_scope(p, regional, engine):
    known = set(q(engine, "SELECT iso3 FROM country")["iso3"])
    ck(set(regional) <= known, f"regional codes not in country: {set(regional) - known}")
    w = p["in_window"]
    print(f"  window {w.sum()} -> has iso3 {(w & p['has_iso3']).sum()} -> not regional {p['in_scope'].sum()}")


######## variables ########

def read_pid_date(engine, pid_types):
    return q(engine,
             "SELECT pd.project_id, MIN(d.doc_date) AS value FROM project_document pd "
             "JOIN document d USING (doc_id) WHERE d.doc_type IN :types GROUP BY pd.project_id",
             types=list(pid_types))


def read_var(engine, v, pid_types):
    if v["var"] == "pid_first_date":
        df = read_pid_date(engine, pid_types)
    else:
        df = q(engine, v["sql"])
    if v["var"] == "is_infra":
        # main sector = largest sector_percent (R: first_sector_infra); ties: first row, like R's with_ties = FALSE
        df = (df.sort_values(["project_id", "sector_percent"], ascending=[True, False])
                .drop_duplicates("project_id")[["project_id", "value"]])
    key = ["project_id"] if v["kind"] == "project" else ["iso3", "year"]
    ck(not df.duplicated(key).any(), f"{v['var']}: source not unique on {key}")
    return df


def attach(p, df, v):
    """Left join one variable; returns the project frame with value_<var>, null_<var>."""
    var = v["var"]
    if v["kind"] == "project":
        out = p.merge(df.rename(columns={"value": f"value_{var}"}), on="project_id", how="left")
    else:
        d = df.rename(columns={"year": "approval_year", "value": f"value_{var}"})
        d["approval_year"] = d["approval_year"].astype("Int64")
        out = p.merge(d, on=["iso3", "approval_year"], how="left")
    ck(len(out) == len(p), f"{var}: join changed rows {len(p)} -> {len(out)}")
    out[f"null_{var}"] = out[f"value_{var}"].isna().astype(int)
    return out


######## raw snapshots: what each loader started with ########

def raw_sets(loaders, countries):
    """{(loader, code): {"loader_unexplained": set, "loader_rule:<x>": set}} of (iso3, year) with a raw value.
    Reads each loader's own snapshot with its own functions, before its country filter."""
    out = {}

    cfg, f = loaders["wb_indicator"]
    raw = f.read_raw(cfg.RAW_SNAPSHOT, False, cfg.WB_API, cfg.INDICATORS, cfg.YEAR_MIN, cfg.YEAR_MAX)
    has = raw[raw["value"].notna()]
    for code, g in has.groupby("indicator_code"):
        out[("wb_indicator", code)] = {"loader_unexplained": set(zip(g["iso3"], g["year"].astype(int)))}

    cfg, f = loaders["dac_oda"]
    raw = f.read_raw(cfg.DAC_URL, cfg.DAC_PARAMS, cfg.RAW_SNAPSHOT, False)
    _, df = f.keep_countries(raw, countries, cfg.ISO3_RECODE, cfg.YEAR_MIN, cfg.YEAR_MAX)
    df = df[df["OBS_VALUE"].notna()]
    out[("dac_oda", None)] = {"loader_unexplained": set(zip(df["iso3"], df["TIME_PERIOD"].astype(int)))}

    cfg, f = loaders["trade_china"]
    raw = f.read_raw(cfg.IMTS_URL, cfg.IMTS_HEADERS, cfg.RAW_SNAPSHOT, False)
    wide = f.sum_china(f.recode_and_window(raw, cfg.ISO3_RECODE, cfg.YEAR_MIN, cfg.YEAR_MAX), cfg.INDICATOR_COL)
    wide = wide[wide["exports_to_china_usd"].notna()]
    out[("trade_china", None)] = {"loader_unexplained": set(zip(wide["iso3"], wide["year"].astype(int)))}

    cfg, f = loaders["china_fdi"]
    raw = f.read_raw(cfg.DIP_URL, cfg.DIP_HEADERS, cfg.RAW_SNAPSHOT, False)
    best = f.pick_perspective(raw, cfg.DV_PREFERENCE)
    # all years (no window) so a pre-YEAR_MIN raw value would show up
    total = f.sum_china(best, cfg.ISO3_RECODE, 1900, 2100, cfg.CHINA, cfg.MAINLAND, cfg.NEED_ONE_OF)
    anyv = best.assign(iso3=best["COUNTRY"].replace(cfg.ISO3_RECODE))
    tot = total[total["fdi_stock_chn_hkg_mac_usd"].notna()]
    out[("china_fdi", None)] = {
        "loader_unexplained": set(zip(tot["iso3"], tot["year"].astype(int))),
        # value for Macao only: the loader sets the total NULL (NEED_ONE_OF)
        "loader_rule:macao_only_set_null": set(zip(anyv["iso3"], anyv["TIME_PERIOD"].astype(int))),
    }
    print(f"  china_fdi raw years: {int(raw['TIME_PERIOD'].min())}-{int(raw['TIME_PERIOD'].max())}")
    return out


def sector_rows(loaders, engine, wb_path):
    """project_sector loader steps 1-4 on the local WB file: which projects had sector rows,
    and which kept at least one row with a major sector (the loader drops the rest)."""
    cfg, f = loaders["project_sector"]
    sector_import, header = f.read_sector_data(wb_path, cfg.WB_SECTOR_OPTION, cfg.WB_SECTOR_RENAME)
    as_of = f.wb_as_of_date(header, cfg.WB_AS_OF_PATTERN)
    df = f.add_approval_year(sector_import, f.read_project_year(engine, cfg.PROJECT_TABLE))
    df = f.remap_urban_subsector(df, cfg.URBAN_DEVELOPMENT_SUBSECTOR_REMAP,
                                 f.fy17_code_to_name(cfg.RENAME_MAJOR_SECTOR_FY17_DICT))
    df = f.rename_major_sector(df, cfg.RENAME_MAJOR_SECTOR_FY17_DICT, cfg.RENAME_MAJOR_SECTOR_2025_DICT,
                               cfg.TAXONOMY_2025_FIRST_YEAR)
    any_row = set(df["project_id"])
    kept = set(df.loc[df["major_sector_name"].notna(), "project_id"])
    return any_row, kept, as_of


def post_check_sector_as_of(engine, as_of):
    db = q(engine, "SELECT MAX(as_of_date) d FROM load_log WHERE source = 'wb_project_sector'")["d"].iloc[0]
    same = pd.Timestamp(db) == pd.Timestamp(as_of)
    print(f"  local WB file as of {as_of}; project_sector loaded as of {db}"
          + ("" if same else "  <-- DIFFERENT: is_infra loader reasons are approximate"))
    return same


######## why null ########

def rule_for(var, loader_cfg, iso3, year):
    """The loader rule that removes (iso3, year) for this variable, else None."""
    if iso3 in set(getattr(loader_cfg, "NOT_A_COUNTRY", [])):
        return "loader_rule:NOT_A_COUNTRY"
    ymin, ymax = getattr(loader_cfg, "YEAR_MIN", None), getattr(loader_cfg, "YEAR_MAX", None)
    if ymin is not None and not (ymin <= year <= ymax):
        return f"loader_rule:year_window_{ymin}_{ymax}"
    if iso3 in set(getattr(loader_cfg, "EXCLUDE_HOST", [])):
        return "loader_rule:EXCLUDE_HOST"
    if iso3 in set(getattr(loader_cfg, "EXPECTED_UNMATCHED", [])):
        return "loader_rule:EXPECTED_UNMATCHED"
    if var == "ideal_pt_chn" and iso3 == "CHN":
        return "source_gap:self_pair"
    return None


def reason_cy(df, v, loaders, raws):
    """Reason for every null of a country-year var, one per (iso3, year)."""
    var = v["var"]
    cfg = loaders[v["loader"]][0]
    raw = raws.get(v["raw"]) if v["raw"] else None
    nulls = df.loc[df[f"null_{var}"] == 1, ["iso3", "approval_year"]].dropna().drop_duplicates()
    reasons = {}
    for iso3, year in nulls.itertuples(index=False):
        r = rule_for(var, cfg, iso3, int(year))
        if r is None and raw is not None:
            for label, s in raw.items():   # loader_unexplained checked first (dict order)
                if (iso3, int(year)) in s:
                    r = label
                    break
        reasons[(iso3, int(year))] = r or "source_gap"
    key = list(zip(df["iso3"], df["approval_year"].fillna(-1).astype(int)))
    # no iso3 or no approval year: there's no country-year to look up
    return pd.Series([reasons.get(k, "scope:no_iso3_or_year") if n else None
                      for k, n in zip(key, df[f"null_{var}"])], index=df.index)


def reason_project(df, var, sector_any, sector_kept):
    null = df[f"null_{var}"] == 1
    if var == "is_infra":
        pid = df["project_id"]
        r = pd.Series("source_gap", index=df.index)
        r[pid.isin(sector_any) & ~pid.isin(sector_kept)] = "loader_rule:no_major_sector"
        r[pid.isin(sector_kept)] = "loader_unexplained"
        return r.where(null)
    return pd.Series("source_gap", index=df.index).where(null)


######## summaries ########

def model_vars(vars_, model):
    return [v["var"] for v in vars_ if v["models"] == "all" or model in v["models"]]


def model_order(vars_, model):
    """Project vars first, then country-year, each in VARS order."""
    mv = set(model_vars(vars_, model))
    return ([v["var"] for v in vars_ if v["kind"] == "project" and v["var"] in mv]
            + [v["var"] for v in vars_ if v["kind"] == "cy" and v["var"] in mv])


def waterfall(p, vars_, model):
    rows = [("all projects", 0, len(p))]
    keep = pd.Series(True, index=p.index)
    for step in ["in_window", "has_iso3", "not_regional"]:
        drop = keep & ~p[step]
        keep &= p[step]
        rows.append((f"scope: {step}", int(drop.sum()), int(keep.sum())))
    for var in model_order(vars_, model):
        drop = keep & (p[f"null_{var}"] == 1)
        keep &= p[f"null_{var}"] == 0
        rows.append((f"null: {var}", int(drop.sum()), int(keep.sum())))
    rows.append(("kept", 0, int(keep.sum())))
    w = pd.DataFrame(rows, columns=["step", "dropped", "remaining"])
    ck(w["dropped"].sum() + keep.sum() == len(p), f"{model} waterfall doesn't add up")
    return w


def first_and_only(p, vars_, model):
    order = model_order(vars_, model)
    nulls = p[[f"null_{v}" for v in order]].to_numpy()
    first = [order[row.argmax()] if row.any() else None for row in nulls]
    only = [order[row.argmax()] if row.sum() == 1 else None for row in nulls]
    s = p["in_scope"]
    return (pd.Series(first, index=p.index).where(s), pd.Series(only, index=p.index).where(s),
            pd.Series(nulls.sum(axis=1), index=p.index))


def top_k(s, k=5):
    vc = s.value_counts().head(k)
    return "; ".join(f"{i} {n}" for i, n in vc.items())


def summarise_vars(p, vars_):
    sc = p[p["in_scope"]]
    rows = []
    for v in vars_:
        var = v["var"]
        n = sc[f"null_{var}"] == 1
        r = sc.loc[n, f"reason_{var}"]
        row = {"var": var, "kind": v["kind"], "source": v["source"],
               "models": "all" if v["models"] == "all" else ",".join(v["models"]),
               "in_scope": len(sc), "any": int(n.sum()),
               "source_gap": int(r.str.startswith("source_gap").sum()),
               "loader_rule": int(r.str.startswith("loader_rule").sum()),
               "loader_unexplained": int((r == "loader_unexplained").sum())}
        for m in ["prep", "impl", "env"]:
            row[f"only_{m}"] = int((sc[f"only_{m}"] == var).sum()) if var in model_vars(vars_, m) else None
        row["top_countries"] = top_k(sc.loc[n, "iso3"])
        row["top_years"] = top_k(sc.loc[n, "approval_year"])
        if var == "totalamt":
            row["note"] = f"zero (not null, not counted): {int((sc['value_totalamt'] == 0).sum())}"
        rows.append(row)
    out = pd.DataFrame(rows)
    ck((out["any"] == out["source_gap"] + out["loader_rule"] + out["loader_unexplained"]).all(),
       "reason split doesn't add up to any")
    return out


def loader_drops(p, vars_):
    """Each loader rule: how many in-window country-years and projects it nulls, per variable."""
    w = p[p["in_window"] & p["has_iso3"]]
    rows = []
    for v in vars_:
        r = w[f"reason_{v['var']}"]
        for label, g in w[r.notna() & ~r.eq("source_gap")].groupby(r):
            rows.append({"var": v["var"], "loader": v.get("loader", "project"), "reason": label,
                         "projects_in_window": len(g), "projects_in_scope": int(g["in_scope"].sum()),
                         "country_years": g[["iso3", "approval_year"]].drop_duplicates().shape[0],
                         "countries": top_k(g["iso3"], 8)})
    return pd.DataFrame(rows)


def no_iso3_names(p, wb_path, option):
    """Projects the country_project loader left without iso3 (no country_alternate match), by WB name."""
    names = pd.read_excel(wb_path, **option).rename(columns={"id": "project_id"})
    miss = p[p["in_window"] & ~p["has_iso3"]].merge(names, on="project_id", how="left")
    out = (miss.groupby(miss["countryshortname"].fillna("<not in local file>"))
               .size().rename("projects_in_window").reset_index()
               .sort_values("projects_in_window", ascending=False))
    out.insert(0, "loader", "country_project")
    out.insert(1, "reason", "loader_rule:no_country_alternate_match")
    return out


def reason_string(p, vars_):
    cols = [(v["var"], f"reason_{v['var']}") for v in vars_]
    return p.apply(lambda r: "; ".join(f"{var}:{r[c]}" for var, c in cols if pd.notna(r[c])), axis=1)
