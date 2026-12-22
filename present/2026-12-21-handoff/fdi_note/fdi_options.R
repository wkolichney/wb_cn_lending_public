## China FDI options: descriptive stats and a by_source drop log per option.
## Reuses every rule from r_code/new/02_drop_log.R (runs its sections A-G, skips its save),
## so the only thing that changes between options is the China FDI column (or the 2009 cut).
## Output: fdi_options.xlsx next to this file.
library(tidyverse)

ROOT     <- "C:/Users/wkolichn/global_china_initiative/wb_cn_lending"
DROP_LOG <- file.path(ROOT, "r_code/new/02_drop_log.R")
OUT_FILE <- file.path(ROOT, "present/2026-12-21-handoff/fdi_note/fdi_options.xlsx")

src <- readLines(DROP_LOG)
eval(parse(text = src[seq_len(grep("^## H\\. Save", src) - 1)]))   # p, CONTROLS, CTRL_ORDER, STEPS, make_by_source, ck

## A. Option columns (only the two not already built in 01_clean) ##
p <- p %>%
  mutate(fdi_chn_reported = if_else(fdi_source_chn == "reported", fdi_stock_chn_usd, NA_real_),
         fdi_no_derived0  = if_else(fdi_source_chn_hkg_mac == "derived" & fdi_stock_chn_hkg_mac_usd == 0,
                                    NA_real_, fdi_stock_chn_hkg_mac_usd),
         ok_2009          = is.na(approval_year) | approval_year >= 2009)

OPTIONS <- tribble(
  ~option, ~column,                     ~rule,                                                                    ~risk,
  "A_baseline",      "fdi_stock_chn_hkg_mac_usd", "CHN+HKG+MAC; per counterpart reported (O), else derived from China's report (SCC)", "derived = China's mirror report; no source before 2009",
  "B_reported_only", "fdi_reported",              "A, but only when every counterpart is reported (drops derived and mixed)",     "loses host-unreported countries, mostly small/poor",
  "C_mainland",      "fdi_chn_only",              "Mainland China only, reported else derived",                                   "misses Chinese money routed through HKG",
  "D_mainland_rep",  "fdi_chn_reported",          "Mainland China only, reported only",                                           "both of the above",
  "E_no_derived0",   "fdi_no_derived0",           "A, but derived values of exactly 0 set to NA (November note's test)",          "a derived 0 is China saying it has no position",
  "F_fill0_dummy",   "fdi_fill0",                 "A with NA set to 0, plus fdi_missing dummy in the model",                      "2000-08 is all filled: the dummy absorbs those years",
  "G_no_fdi",        NA,                          "China FDI left out of the controls",                                           "no China FDI control at all",
  "H_from_2009",     "fdi_stock_chn_hkg_mac_usd", "A, with the sample cut to approvals 2009-2021",                                "loses every 2000-08 project")

## B. Descriptive stats per option (USD millions; projects that pass every scope/WB-data flag) ##
pool <- p %>% filter(ok_all)
describe <- function(x, yr, label) {
  ok <- !is.na(x); v <- x[ok] / 1e6
  tibble(option = label, n = length(x), n_value = sum(ok), coverage_pct = round(100 * mean(ok), 1),
         cov_2000_08_pct = round(100 * mean(ok[yr <= 2008]), 1), cov_2009_21_pct = round(100 * mean(ok[yr >= 2009]), 1),
         n_zero = sum(v == 0), n_negative = sum(v < 0), n_log_ok = sum(v > 0),
         mean_mn = round(mean(v), 1), sd_mn = round(sd(v), 1),
         p10_mn = round(quantile(v, .10, names = FALSE), 1), median_mn = round(median(v), 1),
         p90_mn = round(quantile(v, .90, names = FALSE), 1), min_mn = round(min(v), 1), max_mn = round(max(v), 1))
}
desc_for <- function(d) {
  opts <- OPTIONS %>% filter(!is.na(column))
  map2_dfr(opts$option, opts$column, \(o, col) {
    dd <- if (o == "H_from_2009") filter(d, approval_year >= 2009) else d
    out <- describe(dd[[col]], dd$approval_year, o)
    if (o == "F_fill0_dummy") out$n_filled <- sum(dd$fdi_missing == 1)
    out
  })
}
desc_projects <- desc_for(pool)
desc_country_year <- desc_for(pool %>% distinct(iso3, approval_year, .keep_all = TRUE))

# How close each alternative is to the baseline where both have a value
agree <- OPTIONS %>% filter(!is.na(column), column != "fdi_stock_chn_hkg_mac_usd") %>%
  mutate(n_both = map_int(column, \(c) sum(!is.na(pool[[c]]) & !is.na(pool$fdi_stock_chn_hkg_mac_usd))),
         corr_with_A = map_dbl(column, \(c) round(cor(pool[[c]], pool$fdi_stock_chn_hkg_mac_usd, use = "complete.obs"), 3)),
         share_equal_A = map_dbl(column, \(c) round(mean(pool[[c]] == pool$fdi_stock_chn_hkg_mac_usd, na.rm = TRUE), 3))) %>%
  select(option, n_both, corr_with_A, share_equal_A)

ck(desc_projects$n_value[desc_projects$option == "A_baseline"] == sum(!is.na(pool$fdi_stock_chn_hkg_mac_usd)),
   "baseline coverage counted on the ok_all pool")
ck(desc_projects$n_zero[desc_projects$option == "A_baseline"] - desc_projects$n_zero[desc_projects$option == "E_no_derived0"] == 83,
   "option E removes the 83 derived zeros")

## C. by_source per option ##
by_source_for <- function(o) {
  row <- OPTIONS %>% filter(option == o)
  if (o == "G_no_fdi")
    return(make_by_source(CONTROLS[names(CONTROLS) != "china_fdi"], CTRL_ORDER[names(CTRL_ORDER) != "China FDI"]))
  ctrl <- CONTROLS; ctrl[["china_fdi"]] <- row$column
  if (o == "H_from_2009") {                                    # extra scope step, right after the 2000-21 window
    old <- STEPS
    STEPS <<- add_row(STEPS, group = "scope", step = "approved 2000-08", ok_col = "ok_2009", .after = 1)
    on.exit(STEPS <<- old)
  }
  make_by_source(ctrl, CTRL_ORDER)
}
by_opt <- set_names(OPTIONS$option) %>% map(by_source_for)

iwalk(by_opt, \(d, o) ck(all(tapply(d$projects, d$model, sum) == nrow(p)), paste0(o, ": each model adds up to 28,324")))
kept_of <- \(o) by_opt[[o]] %>% filter(group == "kept") %>% pull(projects)
ck(identical(kept_of("A_baseline"), by_source$projects[by_source$group == "kept"]), "A matches the drop log's by_source")
ck(identical(kept_of("G_no_fdi"),   by_source_nofdi$projects[by_source_nofdi$group == "kept"]), "G matches by_source_nofdi")
ck(identical(kept_of("F_fill0_dummy"), kept_of("G_no_fdi")), "F keeps the same projects as G (fill0 never drops)")

kept <- imap_dfr(by_opt, \(d, o) d %>% filter(group == "kept") %>% select(model, projects) %>% mutate(option = o)) %>%
  pivot_wider(names_from = model, values_from = projects) %>%
  left_join(OPTIONS %>% select(option, rule, risk), by = "option")
print(kept %>% select(option, prep, impl, env))

## D. Save ##
names(by_opt) <- paste0("by_source_", names(by_opt))
OUT <- c(list(options = OPTIONS, kept = kept, desc_projects = desc_projects,
              desc_country_year = desc_country_year, agree_with_A = agree), by_opt)
writexl::write_xlsx(OUT, OUT_FILE)
cat("saved:", OUT_FILE, "\n")
