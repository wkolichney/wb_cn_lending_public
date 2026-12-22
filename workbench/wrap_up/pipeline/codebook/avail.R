## Table 3 of the codebook: availability computed from the frozen export (never typed by hand).
## Writes _out/avail.json: the numbers for the codebook availability table (N, % null, years). Families (sector_{k}_*, {doc}_{first|last}_*) are one row.
library(tidyverse)

ROOT <- "C:/Users/wkolichn/global_china_initiative/wb_cn_lending"
FILE <- file.path(ROOT, "dataset/export/2026-12-21-0624-project_document_regression.xlsx")
FLAG <- file.path(ROOT, "dataset/export/2026-12-21-reg_flagged.rds")   # for the in-scope (ok_all) share
OUT  <- file.path(ROOT, "workbench/wrap_up/pipeline/codebook/_out/avail.json")
dir.create(dirname(OUT), showWarnings = FALSE)

pj <- readxl::read_excel(FILE, "project", guess_max = 30000)
cy <- readxl::read_excel(FILE, "ctrl_cy", guess_max = 5000)
st <- readxl::read_excel(FILE, "steel")
fl <- readRDS(FLAG)
in_scope <- fl$ok_all[match(pj$project_id, fl$project_id)]
stopifnot(nrow(pj) == 28324, sum(in_scope, na.rm = TRUE) == 9695)

family <- function(n) n %>%
  str_replace("^sector_\\d_", "sector_{k}_") %>%
  str_replace("^(icr|isr|pad|pid|pid_isds|pp|prog_id)_(first|last)_(id|name|date)$", "{doc}_{first|last}_\\3")

one_sheet <- function(d, yr, sheet, scope = NULL) map_dfr(names(d), \(c) {
  ok <- !is.na(d[[c]])
  tibble(sheet, family = family(c), n = sum(ok), pct = 100 * mean(ok),
         pct_in = if (is.null(scope)) NA_real_ else 100 * mean(ok[scope %in% TRUE]),
         ymin = if (any(ok)) min(yr[ok], na.rm = TRUE) else NA, ymax = if (any(ok)) max(yr[ok], na.rm = TRUE) else NA)
})
a <- bind_rows(one_sheet(pj, pj$approval_year, "project", in_scope),
               one_sheet(cy, cy$year, "ctrl_cy"), one_sheet(st, st$year, "steel"))

out <- a %>%
  group_by(sheet, family) %>%
  summarise(members = n(), n_min = min(n), n_max = max(n),
            pct_min = round(min(pct), 1), pct_max = round(max(pct), 1),
            pin_min = round(min(pct_in), 1), pin_max = round(max(pct_in), 1),
            ymin = suppressWarnings(min(ymin, na.rm = TRUE)), ymax = suppressWarnings(max(ymax, na.rm = TRUE)),
            .groups = "drop") %>%
  mutate(order = match(family, unique(family(c(names(pj), names(cy), names(st)))))) %>%
  arrange(factor(sheet, c("project", "ctrl_cy", "steel")), order) %>%
  select(-order)

jsonlite::write_json(list(rows = out, n_project = nrow(pj), n_cy = nrow(cy), n_steel = nrow(st),
                          n_in_scope = sum(in_scope, na.rm = TRUE)),
                     OUT, digits = NA, auto_unbox = TRUE, na = "null")
cat("ok: wrote", nrow(out), "availability rows to", OUT, "\n")
