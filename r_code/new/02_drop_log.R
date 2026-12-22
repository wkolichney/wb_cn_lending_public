library(tidyverse)

ROOT    <- "C:/Users/wkolichn/global_china_initiative/wb_cn_lending"
OUT_DIR <- file.path(ROOT, "dataset/export")
OK_COLS <- c("ok_window", "ok_country", "ok_sector", "ok_amount", "ok_status")   # same as 01_clean.R

ck <- function(ok, msg) if (!isTRUE(ok)) stop("CHECK FAILED: ", msg) else cat("ok:", msg, "\n")

p <- readRDS(file.path(OUT_DIR, "2026-12-21-reg_flagged.rds"))
ck(identical(p$ok_all, rowSums(p[OK_COLS]) == length(OK_COLS)), "ok_all = every OK_COLS rule")

## A. Baseline: role -> column. A project is kept when every column is non-NA ##
CONTROLS <- c(
  amount = "curr_total_commitment", project_cost = "curr_project_cost",
  gdp = "gdp_const", pop = "pop", gdp_growth = "gdp_growth",
  resource_rents = "resource_rents", oil_rents = "oil_rents", gas_rents = "gas_rents",
  fdi_pct_gdp = "fdi_pct_gdp", ext_debt_gni = "ext_debt_gni",
  inflation = "inflation_f", trade = "trade_pct_gdp_f",
  wgi_ge = "wgi_ge", wgi_pv = "wgi_pv", dac_oda = "oda_disb_usd_mn",
  ideal_pt_chn = "ideal_pt_chn", ideal_pt_usa = "ideal_pt_usa", china_exp_pct = "china_exp_pct",
  china_fdi = "fdi_stock_chn_hkg_mac_usd", dsa = "dsa", sp_rating = "sp_rating_num",
  democracy = "v2x_polyarchy", pubcorr = "v2x_pubcorr", conflicts = "num_conflicts")
MODELS <- list(prep = c(outcome = "d1", CONTROLS),
               impl = c(outcome = "d2", CONTROLS),
               env  = c(outcome = "env_risk_esf", CONTROLS))   # A/B/C, else ESF (H=3, S=2, M=2, L=1)

kept_n <- function(spec) sum(p$ok_all & complete.cases(p[unname(spec)]))
swap   <- function(spec, sw) { hit <- intersect(names(sw), names(spec)); spec[hit] <- sw[hit]; spec }

## B. Alternative choices: role -> replacement column, and the risk it carries ##
TOGGLES <- tribble(
  ~toggle,               ~swap,                                                  ~risk,
  "start: plain PID",    c(outcome_prep = "d1_pid"),                             "drops PID/ISDS and Program ID documents",
  "start: no PAD",       c(outcome_prep = "d1_nopad"),                           "baseline uses PAD (~8 months later) when no PID",
  "fdi: Mainland only",  c(china_fdi = "fdi_chn_only"),                          "leaves out HKG conduit money",
  "fdi: reported only",  c(china_fdi = "fdi_reported"),                          "drops derived (China's mirror) values",
  "fdi: NA=0 + dummy",   c(china_fdi = "fdi_fill0"),                             "2000-08 has no IMF source; needs fdi_missing dummy",
  "dsa: NA = level",     c(dsa = "dsa_level"),                                   "'Not assessed' as its own level",
  "s&p: NA=0 + dummy",   c(sp_rating = "sp_fill0"),                              "needs sp_unrated dummy",
  "s&p: carry forward",  c(sp_rating = "sp_cf_num"),                             "fills only 2024-25 (S&P ends 2023): no gaps inside 2000-21, so +0",
  "oda: NA=0",           c(dac_oda = "oda_fill0"),                               "no row may not mean no aid",
  "oda: log(x+1) cost",  c(dac_oda = "oda_logsafe"),                             "negative ODA <= -1 becomes NaN under log(x+1)",
  "wgi: 2001 interp",    c(wgi_ge = "wgi_ge_interp", wgi_pv = "wgi_pv_interp"),  "2001 = mean of 2000 and 2002",
  "ideal_chn: CHN=0",    c(ideal_pt_chn = "ideal_chn_self0"),                    "China's distance to itself",
  "oil/gas: NA=0",       c(oil_rents = "oil_rents0", gas_rents = "gas_rents0"),  "NA may mean no data, not no rents",
  "inflation: no defl",  c(inflation = "inflation"),                             "baseline fills CPI with GDP deflator",
  "trade: no BoP",       c(trade = "trade_pct_gdp"),                             "baseline fills trade with BoP",
  "env: A/B/C only",     c(outcome_env = "env_risk_num"),                        "drops every ESF-era project (no A/B/C category)"
)
apply_toggle <- function(spec, sw, model) {
  names(sw)[names(sw) == paste0("outcome_", model)] <- "outcome"
  swap(spec, sw)
}

BUNDLES <- list(
  `easier stats` = c("oda: log(x+1) cost", "wgi: 2001 interp", "ideal_chn: CHN=0"),
  `harder stats` = c("wgi: 2001 interp", "ideal_chn: CHN=0", "dsa: NA = level", "s&p: NA=0 + dummy",
                     "fdi: NA=0 + dummy", "oda: NA=0", "oil/gas: NA=0"))
ck(all(unlist(BUNDLES) %in% TOGGLES$toggle), "every bundle step is a toggle")

## C. Scope waterfall ##
kept <- sapply(seq_along(OK_COLS), \(i) sum(rowSums(p[OK_COLS[1:i]]) == i))
waterfall <- tibble(rule = OK_COLS, dropped = c(nrow(p), head(kept, -1)) - kept, kept = kept)

## D. Per model: any/only per role, toggles, bundles ##
any_only <- toggles <- bundles <- list()
for (m in names(MODELS)) {
  base <- MODELS[[m]]
  na   <- is.na(as.matrix(p[p$ok_all, unname(base)])); colnames(na) <- names(base)
  any_only[[m]] <- tibble(model = m, role = names(base), column = unname(base),
                          any = colSums(na), only = colSums(na & rowSums(na) == 1)) %>%
    arrange(desc(only), desc(any))
  b0 <- kept_n(base)
  toggles[[m]] <- TOGGLES %>%
    mutate(model = m, baseline = b0,
           kept = map_int(swap, \(sw) kept_n(apply_toggle(base, sw, m))),
           change = kept - baseline) %>%
    filter(map_lgl(swap, \(sw) any(names(sw) %in% c(names(base), paste0("outcome_", m))))) %>%
    select(model, toggle, baseline, kept, change, risk)
  bundles[[m]] <- imap_dfr(BUNDLES, \(steps, bname) {
    spec <- base; out <- tibble(model = m, bundle = bname, step = "baseline", kept = b0)
    for (t in steps) {
      spec <- apply_toggle(spec, TOGGLES$swap[[which(TOGGLES$toggle == t)]], m)
      out  <- add_row(out, model = m, bundle = bname, step = t, kept = kept_n(spec))
    }
    mutate(out, change = kept - lag(kept, default = first(kept)))
  })
}
any_only <- bind_rows(any_only); toggles <- bind_rows(toggles); bundles <- bind_rows(bundles)

ck(all(any_only$any >= any_only$only), "any >= only for every role")
ck(all(bundles$kept[bundles$step == "baseline"] ==
         rep(toggles$baseline[!duplicated(toggles$model)], each = length(BUNDLES))),
   "each bundle starts at its model's baseline")

## E. Ledger: first failed scope rule, and baseline keep per model ##
fail <- !as.matrix(p[OK_COLS])
ledger <- p %>%
  transmute(project_id, iso3, approval_year, status,
            drop_reason = if_else(rowSums(fail) == 0, "kept", OK_COLS[max.col(fail, ties.method = "first")]),
            kept_prep = ok_all & complete.cases(p[unname(MODELS$prep)]),
            kept_impl = ok_all & complete.cases(p[unname(MODELS$impl)]),
            kept_env  = ok_all & complete.cases(p[unname(MODELS$env)]))
ck(nrow(ledger) == nrow(p), "ledger has one row per project")

print(waterfall); print(toggles, n = 50); print(bundles, n = 50)

## F. Live "what if" for meetings: apply toggles and/or leave controls out ##
what_if <- function(toggles = character(), drop = character()) {
  bad <- c(setdiff(toggles, TOGGLES$toggle), setdiff(drop, names(CONTROLS)))
  if (length(bad)) stop("unknown toggle/control: ", paste(bad, collapse = ", "))
  map_dfr(names(MODELS), \(m) {
    base <- MODELS[[m]]; spec <- base
    for (t in toggles) spec <- apply_toggle(spec, TOGGLES$swap[[which(TOGGLES$toggle == t)]], m)
    spec <- spec[!names(spec) %in% drop]
    tibble(model = m, baseline = kept_n(base), kept = kept_n(spec), change = kept - baseline)
  })
}

## G. Drops by source, per model (fixed order): what we choose vs what we can't fix ##
DATA_DATE   <- as.Date("2026-12-21")                                # same as 01_clean.R
OUTCOME_SRC <- c(prep = "d1", impl = "d2", env = "env_risk_esf")    # same outcomes as MODELS

why_outcome_na <- list(
  prep = with(p, case_when(is.na(start_date)       ~ "no start document (PID/PAD)",
                           board_date < start_date ~ "start after board date")),
  impl = with(p, case_when(is.na(close_date)       ~ "no closing date",
                           close_date > DATA_DATE  ~ "still open",
                           close_date < board_date ~ "closing before board date")),
  # env split by the raw code, so a real value (F, H, U) isn't shown as a null
  env  = with(p, case_when(!is.na(env_risk_esf)                     ~ NA_character_,
                           envassesmentcategorycode == "F"           ~ "category F (financial intermediary)",
                           envassesmentcategorycode == "U"           ~ "category U (pre-ESF, not on A/B/C scale)",
                           TRUE                                      ~ "no env category or ESF rating")))

STEPS <- tribble(
  ~group,    ~step,                ~ok_col,
  "scope",   "outside 2000-21",    "ok_window",
  "scope",   "regional",           "ok_country",
  "scope",   "dropped / pipeline", "ok_status",
  "wb data", "sector shares",      "ok_sector",
  "wb data", "no commitment",      "ok_amount")

CTRL_ORDER <- list("China FDI" = "china_fdi", "DSA" = "dsa", "S&P rating" = "sp_rating",
                   "other controls" = setdiff(names(CONTROLS), c("china_fdi", "dsa", "sp_rating")))
ck(setequal(unlist(CTRL_ORDER), names(CONTROLS)), "CTRL_ORDER covers every control once")

make_by_source <- function(controls, ctrl_order) map_dfr(names(OUTCOME_SRC), \(m) {
  keep <- rep(TRUE, nrow(p)); rows <- list()
  cut <- function(group, step, ok) {
    rows[[length(rows) + 1]] <<- tibble(model = m, group = group, step = step, projects = sum(keep & !ok))
    keep <<- keep & ok
  }
  for (i in seq_len(nrow(STEPS))) cut(STEPS$group[i], STEPS$step[i], p[[STEPS$ok_col[i]]])
  r <- why_outcome_na[[m]]
  for (lv in sort(unique(na.omit(r[keep])))) cut(if (lv == "still open") "not yet observable" else "wb data", lv, is.na(r) | r != lv)
  cut("wb data", "other outcome NA", !is.na(p[[OUTCOME_SRC[[m]]]]))
  # each project counted once, at the first control group it fails, in this order
  for (g in names(ctrl_order)) cut("controls", g, complete.cases(p[unname(controls[ctrl_order[[g]]])]))
  bind_rows(rows) %>% add_row(model = m, group = "kept", step = "kept", projects = sum(keep))
})

by_source <- make_by_source(CONTROLS, CTRL_ORDER)
ck(all(tapply(by_source$projects, by_source$model, sum) == nrow(p)), "each model's slices add up to 28,324")
ck(identical(by_source$projects[by_source$group == "kept"], c(831L, 777L, 782L)), "kept: prep 831 / impl 777 / env 782")
ck(identical(by_source$projects[by_source$model == "prep" & by_source$group == "controls"], c(4356L, 1971L, 760L, 18L)),
   "prep controls: FDI 4,356 / DSA 1,971 / S&P 760 / other 18")
ck(identical(by_source$projects[by_source$model == "env" & by_source$group == "wb data" & grepl("^category|^no env", by_source$step)],
             c(260L, 40L, 1688L)), "env outcome NA: F 260 / U 40 / null 1,688")

# Same, with China FDI frozen (left out of the controls)
by_source_nofdi <- make_by_source(CONTROLS[names(CONTROLS) != "china_fdi"], CTRL_ORDER[names(CTRL_ORDER) != "China FDI"])
ck(all(tapply(by_source_nofdi$projects, by_source_nofdi$model, sum) == nrow(p)), "no-FDI: each model adds up to 28,324")
ck(identical(by_source_nofdi$projects[by_source_nofdi$group == "kept"], c(1209L, 1249L, 1178L)),
   "no-FDI kept: prep 1,209 / impl 1,249 / env 1,178")

OUT <- list(waterfall = waterfall, any_only = any_only, toggles = toggles, bundles = bundles,
            ledger = ledger, by_source = by_source, by_source_nofdi = by_source_nofdi)

## H. Save (last, so every table above is in it) ##
if (requireNamespace("writexl", quietly = TRUE)) {
  writexl::write_xlsx(OUT, file.path(OUT_DIR, "2026-12-21-r_drop_log.xlsx"))
} else {
  iwalk(OUT, \(df, nm) write_csv(df, file.path(OUT_DIR, paste0("2026-12-21-r_drop_log_", nm, ".csv"))))
}
