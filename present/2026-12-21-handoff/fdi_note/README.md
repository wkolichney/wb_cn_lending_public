# China FDI options (2026-12-21)

Each option changes only the China FDI control. Every other rule is the drop log's (`r_code/new/02_drop_log.R`).
All numbers below are from `fdi_options.xlsx`, produced by `fdi_options.R` (rerun it after rerunning the clean and the drop log).

| Option | What it is | Kept: prep / impl / env |
|---|---|---|
| **A. Baseline** | China + Hong Kong + Macao stock; per counterpart, the host's report, else China's mirror ("derived") report | 831 / 777 / 782 |
| **B. Reported only** | A, but only where every counterpart is host-reported | 363 / 377 / 365 |
| **C. Mainland only** | China alone, reported else derived | 816 / 758 / 767 |
| **D. Mainland, reported only** | China alone, host-reported only | 615 / 608 / 597 |
| **E. No derived zeros** | A, with derived values of exactly 0 set to missing | 831 / 777 / 782 |
| **F. Missing = 0 + dummy** | A, missing set to 0, plus a `fdi_missing` dummy | 1,209 / 1,249 / 1,178 |
| **G. No China FDI** | China FDI left out of the controls | 1,209 / 1,249 / 1,178 |
| **H. From 2009** | A, with the sample cut to approvals 2009–2021 | 831 / 777 / 782 |

## Descriptive checks (9,695 in-scope projects; values in US$ millions)

| Option | Coverage | 2000–08 | 2009–21 | Median | Zeros | Negatives |
|---|---:|---:|---:|---:|---:|---:|
| A | 42.7% | 0% | 66.6% | 387.5 | 195 | 98 |
| B | 18.6% | 0% | 29.0% | 735.1 | 111 | 57 |
| C | 40.7% | 0% | 63.5% | 192.2 | 254 | 111 |
| D | 31.7% | 0% | 49.5% | 197.8 | 145 | 111 |
| E | 41.8% | 0% | 65.2% | 413.5 | 112 | 98 |
| F | 100% (5,560 filled) | 100% | 100% | 0.0 | 5,755 | 98 |

The xlsx also has the same table per unique country-year (`desc_country_year`; 2,396 country-years) and each option's agreement with A (`agree_with_A`).

## What the checks say
1. **No option has any data for 2000–08.** The IMF series starts in 2009, so with any real FDI control every 2000–08 project drops. That's why cutting the sample to 2009 (H) keeps exactly as many projects as A.
2. **Even from 2009, FDI covers only two-thirds of projects.** In H, FDI still drops 1,653 prep projects.
3. **Host-reported data alone covers less than half of what A covers** (18.6% vs 42.7%), so B keeps 363 prep projects instead of 831. B's values equal A's wherever B has one; it only removes the mirror-filled rows.
4. **Mainland only (C) costs little** (−15 prep), but its values differ from A: correlation 0.89, and only 38% of values are identical. Hong Kong carries much of the money.
5. **Removing derived zeros (E) changes no kept count.** The 83 projects it affects drop on another control anyway.
6. **98 projects have a negative stock** (a net position can be negative), and 195 are exactly 0. A log in the regression script would drop or shift these 293. That's a regression-script choice, not a cleaning one.
7. **F keeps the same projects as G.** Filling with 0 never drops anything. The difference is in estimation: F estimates FDI on the 2009+ rows and lets the dummy absorb the filled ones.

## Sheets in `fdi_options.xlsx`
`options`, `kept`, `desc_projects`, `desc_country_year`, `agree_with_A`, then `by_source_A_baseline` … `by_source_H_from_2009`. Each by_source tab has the same layout as the drop log's: scope, WB data, controls (China FDI first), kept, per model. Option H adds a scope row "approved 2000-08".
