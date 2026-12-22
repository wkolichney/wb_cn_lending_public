########################################################
rm(list = ls())
library(tidyverse)
library(readxl)

ROOT <- 'C:/Users/wkolichn/global_china_initiative/wb_cn_lending'
FILE_PATH <- file.path(ROOT, "dataset/export/2026-12-21-project_document_regression.xlsx")
OUT_FILE <- file.path(ROOT, "dataset/export/2026-12-21-r_clean_project_document_regression.xlsx")


## read in regression file ##
df_raw <- read_excel(FILE_PATH, sheet = 'project', guess_max = 30000)
cy <- read_excel(FILE_PATH, sheet = "ctrl_cy", guess_max = 5000)
steel <- read_excel(FILE_PATH, sheet = 'steel')

## Pick up simple #s for data checks ##
n_df <- nrow(df_raw)
n_cy <- nrow(cy)
n_steel <- nrow(steel)

########################################################

####### Methodology Choices ####### 
START_DOC <- "pid_any"   # "pid" or "pid_any"
USE_PAD   <- TRUE        # missing start date -> PAD first date
YEAR_MIN <- 2000; YEAR_MAX <- 2021
REGIONAL <- c("AFE","AFR","AFW","CSS","EAS","LCN","MEA","PSS","SAS","WLD")  # wb_indicator NOT_A_COUNTRY

ck <- function(ok, msg) if (!isTRUE(ok)) stop("CHECK FAILED: ", msg) else cat("ok:", msg, "\n")

ck(n_df == 28324 && ncol(df_raw) == 136, "project 28,324 x 136")
ck(n_cy == 4654, "ctrl_cy 4,654 rows")
ck(!anyDuplicated(df_raw$project_id), "project_id unique")
ck(!anyDuplicated(cy[c("iso3", "year")]), "ctrl_cy unique on (iso3, year)")


#### Data validation variable pick up ####
p <- df_raw %>%
  mutate(
    ok_window  = !is.na(approval_year) & between(approval_year, YEAR_MIN, YEAR_MAX),
    ok_country = !is.na(iso3) & !iso3 %in% REGIONAL,
    start_doc_date = if (START_DOC == "pid_any") pid_any_first_date else pid_first_date,
    start_from_pad = as.integer(USE_PAD & is.na(start_doc_date) & !is.na(pad_first_date)),
    start_date = as.Date(if (USE_PAD) coalesce(start_doc_date, pad_first_date) else start_doc_date),
    ok_start   = !is.na(start_date)
  )


#### Validation Check ####
scope <- p$ok_window & p$ok_country
ck(sum(p$ok_window) == 12150, "12,150 projects in 2000-2021")
ck(sum(scope) == 11441, "11,441 in window and a real country")
ck(sum(scope & p$ok_start) == 9030, "9,030 in scope with a start date (pid_any else PAD)")
ck(sum(scope & p$start_from_pad == 1) == 151, "151 in scope take the PAD date")


#### Sector and commitment rules ####
SECTOR_KEEP_PARTIAL <- TRUE   # keep totals between 0 and 100 (flagged as sector_partial)


p <- p %>%
  mutate(
    sector_class = case_when(
      is.na(sector_total_pct)            ~ "none",
      sector_total_pct == 0              ~ "zero",
      abs(sector_total_pct - 100) < 1e-6 ~ "full",
      sector_total_pct > 100             ~ "over",
      TRUE                               ~ "partial"
    ),
    sector_partial = as.integer(sector_class == "partial"),
    ok_sector = sector_class == "full" | (SECTOR_KEEP_PARTIAL & sector_class == "partial"),
    ok_amount = !is.na(curr_total_commitment) & curr_total_commitment > 0
  )

ck(identical(as.vector(table(p$sector_class[scope])[c("full","partial","zero","over","none")]),
             c(11044L, 225L, 105L, 9L, 58L)), "sector classes in scope: 11044/225/105/9/58")
ck(sum(scope & p$ok_sector) == 11269, "11,269 in scope pass the sector rule")
ck(sum(scope & p$ok_amount) == 11252, "11,252 in scope have commitment > 0 (52 zero, 137 NA out)")



## Country-year fills (on ctrl_cy, then join back) ##
UCDP_COLS  <- c("num_conflicts", "war", "intrastate_conflict")
ucdp_years <- range(cy$year[!is.na(cy$num_conflicts)])   # years UCDP has any row

cy_clean <- cy %>%
  mutate(
    ucdp_filled = as.integer(is.na(num_conflicts) & !iso3 %in% REGIONAL &
                               between(year, ucdp_years[1], ucdp_years[2])),
    across(all_of(UCDP_COLS), ~ if_else(ucdp_filled == 1, 0, .x)),
    conflict_active = as.integer(num_conflicts > 0),
    
    inflation_from_defl = as.integer(is.na(inflation) & !is.na(inflation_deflator)),
    inflation_f         = coalesce(inflation, inflation_deflator),
    
    trade_bop       = (bop_exports_usd + bop_imports_usd) / gdp_usd * 100,
    trade_from_bop  = as.integer(is.na(trade_pct_gdp) & !is.na(trade_bop)),
    trade_pct_gdp_f = coalesce(trade_pct_gdp, trade_bop),
    
    gdp_const = gdp_pc_const * pop
  )
ck(nrow(cy_clean) == n_cy, "ctrl_cy rows unchanged")
ck(sum(cy_clean$ucdp_filled) == 3878, "3,878 country-years get UCDP 0")

CY_VARS <- setdiff(names(cy), c("iso3", "year"))   # controls already merged into project
p <- p %>%
  select(-all_of(CY_VARS)) %>%
  left_join(cy_clean, by = c("iso3", "approval_year" = "year"), relationship = "many-to-one")

ck(nrow(p) == n_df, "project rows unchanged after join")
ck(sum(scope & is.na(p$pop)) == 0, "every in-scope project found its country-year")
ck(sum(scope & is.na(p$inflation_f)) == 41,      "inflation NA 641 -> 41 (600 from deflator)")
ck(sum(scope & is.na(p$trade_pct_gdp_f)) == 140, "trade NA 1,305 -> 140 (1,165 from BoP)")
ck(sum(scope & is.na(p$gdp_const)) == 93,        "gdp_const NA for 93 (gdp_pc_const missing)")


## 6. Status: only projects the Bank actually approved and ran ##
p <- p %>% mutate(ok_status = status %in% c("Active", "Closed"))
ck(sum(scope & p$ok_sector & p$ok_amount & !p$ok_status) == 1405, "1,405 Dropped/Pipeline projects flagged")

## 7. Outcomes: durations in days (logs and winsorizing stay in the regression script) ##
DATA_DATE <- as.Date("2026-12-21")   # export vintage; never Sys.Date(), so reruns give the same answer
clean_dur <- function(days, end_date) if_else(end_date > DATA_DATE | days < 0, NA_real_, days)

p <- p %>%
  mutate(
    board_date = as.Date(boardapprovaldate),
    close_date = as.Date(closingdate),
    d1 = clean_dur(as.numeric(board_date - start_date), board_date),   # prep: start -> board
    d2 = clean_dur(as.numeric(close_date - board_date), close_date),   # impl: board -> closing
    d3 = clean_dur(as.numeric(close_date - start_date), close_date),   # total: start -> closing
    env_risk_num = case_when(envassesmentcategorycode == "A" ~ 3L,
                             envassesmentcategorycode == "B" ~ 2L,
                             envassesmentcategorycode == "C" ~ 1L)
  )

## 8. Controls variable.md says are built in R ##
SP_SCALE <- c("AAA"=22,"AA+"=21,"AA"=20,"AA-"=19,"A+"=18,"A"=17,"A-"=16,"BBB+"=15,"BBB"=14,"BBB-"=13,
              "BB+"=12,"BB"=11,"BB-"=10,"B+"=9,"B"=8,"B-"=7,"CCC+"=6,"CCC"=5,"CCC-"=4,"CC"=3,"C"=2,
              "D"=1,"SD"=1,"RD"=1)   # from wb_data_prep.R:568-576

p <- p %>%
  mutate(
    # H (1 project, 2020) is an ESF "High" code, so it falls to ESF by date; U (pre-2016) falls to None
    env_cat_ctrl = factor(case_when(
      envassesmentcategorycode %in% c("A", "B", "C", "F")                ~ envassesmentcategorycode,
      !is.na(esrc_ovrl_risk_rate) | board_date >= as.Date("2018-10-01") ~ "ESF",
      TRUE                                                               ~ "None"),
      levels = c("B", "A", "C", "F", "None", "ESF")),
    dsa_moderate  = as.integer(dsa == "Moderate"),          # NA dsa stays NA (not "Low")
    dsa_high      = as.integer(dsa == "High"),
    dsa_distress  = as.integer(dsa == "In debt distress"),
    sp_rating_num = unname(SP_SCALE[s_p]),
    china_exp_pct = exports_to_china_usd / gdp_usd * 100
  )

## 9. Variant columns: one per alternative choice (02_drop_log.R compares them) ##
wgi_2001 <- cy %>%
  arrange(iso3, year) %>%
  group_by(iso3) %>%
  mutate(across(c(wgi_ge, wgi_pv),
                ~ if_else(year == 2001 & is.na(.x), (lag(.x) + lead(.x)) / 2, .x),
                .names = "{.col}_interp")) %>%
  ungroup() %>%
  select(iso3, year, wgi_ge_interp, wgi_pv_interp)

# S&P carried forward: a country's last earlier rating fills later gaps, never backward, no max gap
# (December rule, workbench/2026-12-03-insert_documents_sloppy/draft/dsa_sp/carry_forward.py).
# DSA is not carried forward: it has no gap after a country's first assessment (0 country-years to fill).
sp_cf <- cy %>%
  arrange(iso3, year) %>%
  mutate(sp_from_year = if_else(is.na(s_p), NA_real_, as.numeric(year))) %>%
  group_by(iso3) %>%
  fill(s_p, sp_from_year, .direction = "down") %>%
  ungroup() %>%
  transmute(iso3, year, s_p_cf = s_p, sp_cf_age = as.numeric(year) - sp_from_year)
# Result (2026-12-21): all 262 filled country-years are 2024-25 (S&P source ends 2023), so 0 projects gain a value
ck(sum(!is.na(sp_cf$s_p_cf)) - sum(!is.na(cy$s_p)) == 262, "S&P carry-forward fills 262 country-years")
ck(all(sp_cf$year[!is.na(sp_cf$s_p_cf) & is.na(cy$s_p[match(paste(sp_cf$iso3, sp_cf$year), paste(cy$iso3, cy$year))])] >= 2024),
   "every S&P carry-forward fill is 2024 or later (outside 2000-21)")
ck(sum(cy %>% arrange(iso3, year) %>% group_by(iso3) %>% mutate(seen = cumsum(!is.na(dsa)) > 0) %>%
         ungroup() %>% with(is.na(dsa) & seen)) == 0, "DSA has no gap after a country's first assessment")

p <- p %>%
  left_join(wgi_2001, by = c("iso3", "approval_year" = "year"), relationship = "many-to-one") %>%
  left_join(sp_cf,    by = c("iso3", "approval_year" = "year"), relationship = "many-to-one") %>%
  mutate(
    d1_pid          = clean_dur(as.numeric(board_date - as.Date(pid_first_date)), board_date),
    d1_nopad        = clean_dur(as.numeric(board_date - as.Date(pid_any_first_date)), board_date),
    fdi_chn_only    = fdi_stock_chn_usd,
    fdi_reported    = if_else(fdi_source_chn_hkg_mac == "reported", fdi_stock_chn_hkg_mac_usd, NA_real_),
    fdi_missing     = as.integer(is.na(fdi_stock_chn_hkg_mac_usd)),
    fdi_fill0       = coalesce(fdi_stock_chn_hkg_mac_usd, 0),
    dsa_level       = coalesce(dsa, "Not assessed"),
    sp_unrated      = as.integer(is.na(sp_rating_num)),
    sp_fill0        = coalesce(sp_rating_num, 0),
    sp_cf_num       = unname(SP_SCALE[s_p_cf]),                  # carried-forward rating; sp_cf_age = years old
    oda_fill0       = coalesce(oda_disb_usd_mn, 0),
    oda_logsafe     = if_else(oda_disb_usd_mn <= -1, NA_real_, oda_disb_usd_mn),
    ideal_chn_self0 = if_else(iso3 == "CHN", 0, ideal_pt_chn),
    oil_rents0      = coalesce(oil_rents, 0),
    gas_rents0      = coalesce(gas_rents, 0),
    # ESF rating: ESRC column, else an ESF code (H/S/M/L) written in the category column (P168590 has "H")
    esf_code        = coalesce(esrc_ovrl_risk_rate,
                               if_else(envassesmentcategorycode %in% c("H", "S", "M", "L"),
                                       envassesmentcategorycode, NA_character_)),
    env_risk_esf    = coalesce(env_risk_num,
                               case_when(esf_code == "H"           ~ 3L,   # user decision 2026-12-21:
                                         esf_code %in% c("S", "M") ~ 2L,   # H=3, S=2 (or 3: open), M=2, L=1
                                         esf_code == "L"           ~ 1L))
  )

## 10. Keep flag and save ##
OK_COLS <- c("ok_window", "ok_country", "ok_sector", "ok_amount", "ok_status")   # ok_start stays a flag
p     <- p %>% mutate(ok_all = if_all(all_of(OK_COLS)))
clean <- p %>% filter(ok_all)

ck(nrow(p) == n_df, "project rows unchanged (28,324)")
ck(nrow(clean) == 9695, "9,695 projects pass every rule")
ck(sum(!is.na(clean$d1)) == 7936 && sum(!is.na(clean$d2)) == 9023 && sum(!is.na(clean$env_risk_num)) == 7018,
   "kept with outcome: prep 7,936 / impl 9,023 / env 7,018")
ck(sum(!is.na(clean$s_p) & is.na(clean$sp_rating_num)) == 0, "every S&P rating maps to the scale")
ck(sum(is.na(clean$wgi_ge) & !is.na(clean$wgi_ge_interp)) == 298, "WGI 2001 interpolation fills 298 kept projects")
ck(sum(!is.na(clean$env_risk_esf)) == 7707, "env A/B/C + ESF: 7,707 (incl. P168590 with H in the category column)")

OUT_DIR <- file.path(ROOT, "dataset/export")
saveRDS(p,     file.path(OUT_DIR, "2026-12-21-reg_flagged.rds"))   # all rows + flags + variants -> 02_drop_log.R
saveRDS(clean, file.path(OUT_DIR, "2026-12-21-reg_clean.rds"))     # handoff
if (requireNamespace("writexl", quietly = TRUE))
  writexl::write_xlsx(list(project = clean, ctrl_cy = cy_clean, steel = steel), OUT_FILE)