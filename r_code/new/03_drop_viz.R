## Slide charts for the drop log. Reads the by_source sheets of the drop-log xlsx (from 02_drop_log.R),
## so rerunning 01 then this file refreshes every chart. One PNG per chart, 16:9, in FIG_DIR.
library(tidyverse)
library(readxl)

ROOT     <- "C:/Users/wkolichn/global_china_initiative/wb_cn_lending"
DROP_LOG <- file.path(ROOT, "dataset/export/2026-12-21-r_drop_log.xlsx")
FIG_DIR  <- file.path(ROOT, "present/2026-12-21-handoff/fig")
N_WB     <- 28324
dir.create(FIG_DIR, showWarnings = FALSE)

ck <- function(ok, msg) if (!isTRUE(ok)) stop("CHECK FAILED: ", msg) else cat("ok:", msg, "\n")

## A. Look: colors by drop group (dataviz default slots; this order passed validate_palette.js, light mode).
##    Orange/aqua are under 3:1 contrast on white, so every bar carries a direct number label.
GROUP_COL <- c(scope = "#b4b4b4", `wb data` = "#f47230", `not yet observable` = "#6a4ce2",
               controls = "#00b894", kept = "#257de0")
GROUP_LAB <- c(scope = "Scope", `wb data` = "WB data", `not yet observable` = "Not finished yet",
               controls = "Controls", kept = "Kept")
MODEL_LAB <- c(prep = "Preparation", impl = "Implementation", env = "Env. risk")
STEP_LAB  <- c(`outside 2000-21` = "Approved outside 2000-2021", regional = "Regional (no single country)",
               `dropped / pipeline` = "Dropped or pipeline status", `sector shares` = "Sector shares don't add up",
               `no commitment` = "No commitment amount", `no start document (PID/PAD)` = "No PID or PAD date",
               `start after board date` = "Start date after board date", `no closing date` = "No closing date",
               `closing before board date` = "Closing date before board date",
               `still open` = "Still open (closes after Dec 2026)",
               `category F (financial intermediary)` = "Category F (financial intermediary)",
               `category U (pre-ESF, not on A/B/C scale)` = "Category U (pre-ESF, not A/B/C)",
               `no env category or ESF rating` = "No env category or ESF rating",
               DSA = "DSA not rated", `S&P rating` = "S&P not rated")
INK <- "#191919"; INK2 <- "#666666"

theme_slide <- function() theme_minimal(base_size = 17) + theme(
  panel.grid.major.y = element_blank(), panel.grid.minor = element_blank(),
  panel.grid.major.x = element_line(color = "#ececec"),
  plot.title = element_text(face = "bold", color = INK, size = 24), plot.subtitle = element_text(color = INK2),
  plot.title.position = "plot", plot.caption = element_text(color = INK2, hjust = 0),
  axis.text = element_text(color = INK2), axis.title = element_blank(),
  strip.text = element_text(face = "bold", color = INK, hjust = 0), legend.position = "top",
  legend.justification = "left", legend.title = element_blank(), plot.margin = margin(20, 30, 20, 20))
save_fig <- function(g, name) {
  ggsave(file.path(FIG_DIR, name), g, width = 13.33, height = 7.5, dpi = 200, bg = "white")
  cat("saved:", name, "\n")
}
lab_n <- function(x) scales::comma(x)

## B. Read both control sets; one row per (model, reason) ##
read_src <- function(sheet) read_excel(DROP_LOG, sheet = sheet) %>%
  mutate(model = factor(model, names(MODEL_LAB), MODEL_LAB),
         group = factor(group, names(GROUP_COL)),
         label = coalesce(STEP_LAB[step], str_to_sentence(step)))
SETS <- list(with_fdi = read_src("by_source"), no_fdi = read_src("by_source_nofdi"))
SET_NOTE <- c(with_fdi = "China FDI in the controls", no_fdi = "China FDI left out of the controls")

iwalk(SETS, \(d, nm) ck(all(tapply(d$projects, d$model, sum) == N_WB), paste0(nm, ": each model adds up to 28,324")))
same_before_controls <- function(d) d %>% filter(group %in% c("scope", "wb data", "not yet observable"))
ck(identical(same_before_controls(SETS$with_fdi), same_before_controls(SETS$no_fdi)),
   "scope and WB data drops are the same in both sets (FDI only changes controls)")

## C. Charts that don't depend on FDI ##
# C1. Scope: one bar per reason, plus what's left in scope
d <- SETS$with_fdi %>% filter(model == MODEL_LAB[["prep"]], group == "scope")
scope <- bind_rows(d %>% transmute(label, projects, fill = "scope"),
                   tibble(label = "In scope", projects = N_WB - sum(d$projects), fill = "kept")) %>%
  mutate(label = fct_reorder(label, projects))
g <- ggplot(scope, aes(projects, label, fill = fill)) +
  geom_col(width = 0.6) +
  geom_text(aes(label = lab_n(projects)), hjust = -0.15, size = 6, color = INK) +
  scale_fill_manual(values = GROUP_COL, guide = "none") +
  scale_x_continuous(labels = lab_n, expand = expansion(mult = c(0, 0.12))) +
  labs(title = sprintf("%s of %s WB projects are in scope", lab_n(N_WB - sum(d$projects)), lab_n(N_WB)),
       subtitle = "Same for every model: country projects approved 2000-2021, active or closed") +
  theme_slide()
save_fig(g, "01_scope.png")

# C2. WB data: reasons per model (each project counted once, at its first failing reason)
wb <- SETS$with_fdi %>% filter(group %in% c("wb data", "not yet observable"), projects > 0)
g <- ggplot(wb, aes(projects, fct_rev(fct_inorder(label)), fill = group)) +
  geom_col(width = 0.6) +
  geom_text(aes(label = lab_n(projects)), hjust = -0.15, size = 5.5, color = INK) +
  facet_grid(model ~ ., scales = "free_y", space = "free_y", switch = "y") +
  scale_fill_manual(values = GROUP_COL, labels = GROUP_LAB) +
  scale_x_continuous(labels = lab_n, expand = expansion(mult = c(0, 0.1))) +
  labs(title = "The missing start date (prep) and env category (env) are the big WB data gaps",
       subtitle = "Projects dropped after scope, by first failing reason",
       caption = paste("Env category: A/B/C (A=3, B=2, C=1), else ESF rating (H=3, S=2, M=2, L=1).",
                       "F and U have a code but no A/B/C level.", sep = "\n")) +
  theme_slide() + theme(strip.placement = "outside", strip.text.y.left = element_text(angle = 0, vjust = 1))
save_fig(g, "02_wb_data.png")

## D. Charts per control set ##
for (nm in names(SETS)) {
  s <- SETS[[nm]]

  # D1. Down and down: projects left after each stage, per model
  stages <- s %>% group_by(model) %>%
    summarise(`All WB projects`   = N_WB,
              `In scope`          = N_WB - sum(projects[group == "scope"]),
              `WB data usable`    = `In scope` - sum(projects[group %in% c("wb data", "not yet observable")]),
              `Controls complete` = sum(projects[group == "kept"]), .groups = "drop") %>%
    pivot_longer(-model, names_to = "stage", values_to = "left") %>%
    mutate(stage = fct_inorder(stage))
  ck(all(stages %>% group_by(model) %>% summarise(ok = all(diff(left) <= 0)) %>% pull(ok)),
     paste0(nm, ": every stage keeps the same or fewer projects"))
  ctrl_vs_data <- stages %>% pivot_wider(names_from = stage, values_from = left) %>%
    mutate(data_loss = `In scope` - `WB data usable`, ctrl_loss = `WB data usable` - `Controls complete`)
  ck(all(ctrl_vs_data$ctrl_loss > ctrl_vs_data$data_loss), paste0(nm, ": controls drop more than WB data in every model (title claim)"))
  g <- ggplot(stages, aes(stage, left)) +
    geom_col(width = 0.6, fill = GROUP_COL[["kept"]]) +
    geom_text(aes(label = lab_n(left)), vjust = -0.4, size = 5, color = INK) +
    facet_wrap(~model, nrow = 1) +
    scale_y_continuous(labels = lab_n, expand = expansion(mult = c(0, 0.1))) +
    scale_x_discrete(labels = \(x) str_wrap(x, 10)) +
    labs(title = "After scope, the controls cut more projects than WB data gaps do",
         subtitle = paste0("Projects left after each stage · ", SET_NOTE[[nm]])) +
    theme_slide() + theme(panel.grid.major.x = element_blank(), panel.grid.major.y = element_line(color = "#ececec"))
  save_fig(g, paste0("03_down_and_down_", nm, ".png"))

  # D2. Overview: each model's 28,324 projects split by drop group (kept sits on the baseline, at the left)
  ov <- s %>% group_by(model, group) %>% summarise(projects = sum(projects), .groups = "drop") %>%
    filter(projects > 0) %>%
    group_by(model) %>% mutate(row = paste0(model, "\nkept ", lab_n(projects[group == "kept"]))) %>% ungroup() %>%
    mutate(row = fct_rev(fct_inorder(row)))
  g <- ggplot(ov, aes(projects, row, fill = group)) +
    geom_col(width = 0.6, color = "white", linewidth = 0.8) +
    geom_text(aes(label = if_else(projects >= 900, lab_n(projects), "")), position = position_stack(vjust = 0.5),
              size = 5, color = "white", fontface = "bold") +
    scale_fill_manual(values = GROUP_COL, labels = GROUP_LAB, breaks = names(GROUP_COL)) +
    scale_x_continuous(labels = lab_n, expand = expansion(mult = c(0, 0.02))) +
    labs(title = "Where each model's 28,324 WB projects go",
         subtitle = paste0("Each project counted once, at its first failing step · ", SET_NOTE[[nm]]),
         caption = "Segments under 900 projects are unlabeled; see the WB data and controls charts.") +
    theme_slide()
  save_fig(g, paste0("04_overview_", nm, ".png"))

  # D3. Controls: which control a project fails first, per model
  ct <- s %>% filter(group == "controls") %>% mutate(label = fct_rev(fct_inorder(label)))
  g <- ggplot(ct, aes(projects, label)) +
    geom_col(width = 0.6, fill = GROUP_COL[["controls"]]) +
    geom_text(aes(label = lab_n(projects)), hjust = -0.15, size = 5.5, color = INK) +
    facet_wrap(~model, nrow = 1) +
    scale_x_continuous(labels = lab_n, expand = expansion(mult = c(0, 0.25))) +
    labs(title = sprintf("%s controls do almost all the dropping", if (nm == "with_fdi") "Three" else "Two"),
         subtitle = paste0("Projects dropped at the controls step · ", SET_NOTE[[nm]]),
         caption = paste("Each project counted once, at the first control it fails, in the order shown (top to bottom).",
                         "Other controls = the remaining 21.")) +
    theme_slide()
  save_fig(g, paste0("05_controls_", nm, ".png"))
}
