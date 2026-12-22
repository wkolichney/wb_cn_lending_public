# Ensemble_example: How to wrapup writing

**Paper**: "Sector labels from three World Bank taxonomies are harmonized to the June 2025 taxonomy (Appendix B)."


**Appendix B**: the rules, split weights, judgment calls, and the share of commitments each rule affects.


**Codebook**: (sector_code): definition, values, link to Appendix B.


**Decisions log**: the dated entry, e.g. "kept Flood protection as WWW 100 because RZ isn't a real code".


### file layout

README.md               ← SSDE template (3a, 3c); links to everything below
docs/
  codebook.pdf          ← 3b (variables)
  data_dictionary.csv   ← 3b (machine-readable)
  decisions.md          ← 3b (decisions log)
  data_appendix.md      ← draft of the appendix (4b–4c in prose)
  drop_table.xlsx       ← 4a
code/
  python/README.md      ← dev notes: schema, loaders, API quirks (P-code parsing, country_alternate)
  R/README.md           ← dev notes for the cleaning script (2)