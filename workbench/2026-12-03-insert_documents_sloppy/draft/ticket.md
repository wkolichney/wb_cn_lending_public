# Tickets (Claude, sloppy workbench)

TICKET 3: insert project sector rows + infrastructure flag
Inputs: dataset/import/api/wb_project.xlsx sheet "Sectors" (skiprows=1);
        infra mapping from wb_cn_lending_old/.../insert_wb_sector_manual_id.py;
        SQL `project` table (FK)
Output: tables `sector_infra` (major_sector_name -> condensed_sector, is_infra)
        and `project_sector` (project_id, major_sector_name, sector_name, sector_percent)
        in wb_proj_doc_draft, plus a load_log row
Done when: project_sector row count == Sectors sheet rows; every project_id in `project`;
        unmapped major sectors listed with their row counts; nothing silently dropped.

TICKET 3b: project amounts missing from the Excel
Inputs: WB projects API (fl=id,totalamt,lendprojectcost)
Output: table `project_amount` (project_id, totalamt, lendprojectcost)
Done when: every API project_id in `project`; count of null totalamt reported.

TICKET 3.5: V-Dem democracy insert (replaces polity2)
Inputs: dataset/import/manual/V-Dem-CY-Core-v16_csv/V-Dem-CY-Core-v16.csv; SQL `country`
Output: `democracy` (iso3, year, v2x_polyarchy) in wb_proj_doc_draft, plus load_log row
Done when: every iso3 in `country`; V-Dem countries not in `country` listed;
        project-years (2000-2021) with/without v2x_polyarchy counted vs regression5 polity2.

## Results (2026-12-03, all in wb_proj_doc_draft)

- Recovery of 14,661 docs-only P-codes via projects API: 0 recovered (api_recover.log).
  Their docs are mostly Report / Working Paper / Brief.
- project_sector: 57,987 rows, 23,377 projects; every row now gets is_infra. 6,459 projects' pcts don't sum to 100.
- sector_infra: 31 major-sector names; 6 added by Claude (INFRA_ADDED), confirmed by WB 2017 remap crosswalk.
- sector_infra_historic: 22 pre-2007 sub-sector names (695 rows / 675 projects), name-matched to the
  crosswalk's 2007 sector list. Infra: Urban housing, Pollution control/waste, Tourism, Trade. Rest not infra
  (no sector code in crosswalk). Overrides 54 rows of (Historic)Industry / Small scale enterprise to not infra (SME Finance).
- project_amount: 28,281 rows; totalamt null 14,491 (3,745 within approval 2000-2021).
  Matches regression5 totalamt on 97.6% of 8,001 shared non-null projects.
- democracy (V-Dem v16, as_of 2026-03-13): 23,473 rows, 162 countries. On regression5 projects approved 2000-2021 (8,846):
  polity2 present 6,686 | v2x_polyarchy present 8,202 | v2x-only (recovered) 1,516 | polity2-only 0 | neither 644
  (neither = WB regions AFW/AFE/WLD + small island states V-Dem doesn't cover).
- regression5 ffill check: clean. Real nulls (totalamt 2,626, PID date 2,505), 0 doc ids equal to the
  previous row, 0 iso3-years with >1 GDP value. OK as a baseline.
