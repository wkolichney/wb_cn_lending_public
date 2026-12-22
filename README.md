# World Bank projects and Chinese lending: data pipeline

Builds the project-level regression file used to study World Bank project preparation, implementation and environmental risk alongside Chinese lending.

- **How to rerun everything:** [execute.md](execute.md)
- **Database build and export:** `database/` (MySQL create scripts, loaders, `database/export/`)
- **R cleaning, sample flags and drop log:** `r_code/new/`
- **Variable decisions:** [docs/decision/variable.md](docs/decision/variable.md)
- **Deliverables (codebook, drop table, methodology draft, handoff note):** `workbench/wrap_up/deliver/`

Data files are not in this repository. Most sources are pulled from public APIs by the loaders; the files that must be downloaded by hand are listed in `execute.md`. Sovereign credit ratings come from a commercial source and are not included.
