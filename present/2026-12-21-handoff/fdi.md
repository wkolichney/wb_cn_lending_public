# FDI data
There will be new information given about dropped projects in this deliverable as I failed to see that the regression R code did not read in the country, year inward Chinese FDI variable from IMF's CDIS/DIP.

## Pre-2026-12-21 Deliverable
IMF CDIS (Coordinated Direct Investment Survey): The project regression exports before this deliverable used IMF's CDIS.
- CDIS is deprecated, last updated 2024. 
- I selected label and indicator, *Direction of investment* and *Inward and Direct Investment Positions*, and mistakenly interpreted them to be FDI flow indicators. In reality, these are stock measurements. In the resulting regression exports, the column for a country's inward Chinese FDI for that year was named **china_fdi_flow** 

### November-December Null Analysis
Projected project recounts did not account for inward FDI data from China. My analysis observations dropping from the r code prioritized variables that had a chance to "make it" into the model. However, I created in oversight and did not properly account for the fact that the regression code did not pass the chinese fdi column into the model, therefore not actually being a source of where projects were dropping. See `Original R Code, FDI` and `Most recent given R code "wb_data_prep.R"`


## Original R Code, FDI

Does work with inward FDI data from China:

```md
df <- df %>%
  mutate(across(c(oil_prod, oil_value, gas_prod, gas_value, **china_fdi_flow**), ~ replace_na(., 0)))
```

However, when bringing data to reg_df, used for the regressions, **china_fdi_flow** is not selected

```r
# ── Join China FDI outflow controls into reg_df ───────────────────────────────
if (exists("fdi_t0_lookup") && exists("fdi_lag3_lookup")) {...
```

## wb_data_prep.R, given 12/11/2026

Reads in regression file that has the **china_fdi_flow** IMF CDIS data.
```r
"~/Desktop/project_document_regression3.xlsx"
```

Does not have the same null fills as the previous R code, but still looks for an fdi column name that is not in the given dataset

```r
# ── Join China FDI outflow controls into reg_df ───────────────────────────────
if (exists("fdi_t0_lookup") && exists("fdi_lag3_lookup")) {
  fdi_t0_safe ...
```

These created variables will only be filled with zeros:
```r
if (!"log_china_fdi_t0"   %in% names(reg_df)) reg_df[["log_china_fdi_t0"]]   <- 0
# ...
reg_df[["log_china_fdi_t0"]]   <- ifelse(is.na(reg_df[["log_china_fdi_t0"]]),   0, reg_df[["log_china_fdi_t0"]])
```

There is also a note that this constructed control variable was dropped from the regression
```r
  # Never built in this pipeline (always 0, so fixest dropped them anyway)
  CTRL_DROPPED = {...
  log_china_fdi_t0   = "constant 0: China FDI series not built"...
```

Where it then seems like it will be dropped
```r
# Remove CTRL_DROPPED terms from a control string; add the unrated-S&P and
# grant-only dummies
drop_ctrl <- function(s) {
  v <- trimws(strsplit(s, "\\+")[[1]])
  v <- v[!v %in% names(CTRL_DROPPED)]
```