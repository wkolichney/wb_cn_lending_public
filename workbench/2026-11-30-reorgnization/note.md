# 11/30/2026

## Issue0: Organization

### Problem Statement:

**I initialized a work bench folder as I realize I don't like the current set up i have. The data validation this reorganization calls for is split out to workbench/12_1_2026early_audit/.**

### Implementation:

*so, folder directory should be (make 'attempt2')...*

#### Step0: change dir to
*create new, move old system to archive/*

- archive/ stuff I don't need, but don't want to delete yet

- database
  - create_sql/: .sql files that create tables
  - insert_sql/: .py sqlalchemy insertexecution
  - look_sql/: helpful queries for common FAQ
  - dictionary/
    - backend/: 
      - sql/
      - insert_sql/: python **and** data file(s)
        - data/
          - screenshot/:folder for screenshots of sources, name should include key of zotero_export
          - citation.xlsx: Unsure how to actually go about this... I think I will manually tag the zotero key to the fact i find for a variable
      - zotero_export[date].csv: sources for data notes
    - research/: drafting citations, docx files


- dataset
  - import: files that become imported to mysql db
    - api: The excel/csv version of api files
    - manual: raw files
  - export: files to then be inputted to R

- present: depends on meeting needs (powerpoints, word files, fact sheets, etc.)

- r_code
  - new: r files of my creation
  - original: what yacine made and emailed me

- workbench: the drafting process. This is where sql tables actually get made, usually per day or per project stuff. They should generally follow this template:
  - date_work_summary
    - eda/
    - validation/
    - note.md: split by 4 issues.
      - 0. what I want to accomplish (ex: what dataset I want to insert)
        - problem statement: 1-3 sentences on what is wrong
        - implementation: how I want to solve
      - 1. EDA 
        - input: sql tables, excel files...
        - check: columns and what needs to be checked
        - file: eda output or code files and their description of what they are and what they are doing
      - 2. validation
        - target: "I know I have it when..."
        - file: validation output or code files and their description of what they are and what they are doing
      - 3. conclusion
        - done: paragraph description on what was accomplished
        - where_edit: Remember, this is a workbench. I designer needs to draft a chair here before sending schematics to the factory. This subheading says where in the factory the schematic needs to be sent
        - to_do: What's the next step?
    - plan.graphml: diagram version of note.md
    - draft/: .ipynb and sql files of making tables, inserting..
    - final/: .py and .sql files that then are put in the other folders under attempt2/


## Issue1: EDA

### input

### check

### file


## Issue2: validation

### target

#### file tree (under attempt2/)
  - 1. archive/
  - 2. database/
  - 3. dataset/
  - 4. present/
  - 5. r_code/
  - 6. workbench/
  - 7. .gitignore **no need**
  - 8. database/create_sql/
  - 9. database/insert_sql/
  - 10. database/look_sql/
  - 11. database/dictionary/
  - 12. dataset/import/
  - 13. dataset/export/
  - 14. r_code/new
  - 15. r_code/original
  - 16. archive/workbench/11_21_2026project_country/
  - 17. archive/workbench/11_22_2026project_doc/
  - 18. database/create_sql/country.sql
  - 19. database/create_sql/country_alternate.sql
  - 20. database/create_sql/project.sql
  - 21. database/create_sql/democracy.sql
  - 22. database/insert_sql/country.py
  - 23. database/insert_sql/country_alternate.py
  - 24. database/insert_sql/project.py
  - 25. database/insert_sql/democracy.py
  - 26. database/dictionary/backend/
  - 27. database/dictionary/research/
  - 28. dataset/import/api/
  - 29. dataset/import/manual/
  - 30. workbench/11_30_2026reorgnization/
  - 31. archive/workbench/project_fix/
  - 32. database/dictionary/backend/sql/
  - 33. database/dictionary/backend/insert_sql/
  - 34. database/dictionary/backend/insert_sql/data
  - 35. database/dictionary/backend/insert_sql/data/screenshot/

### file


## Issue3: conclusion

### done


### where_edit

### to_do

#### documentation

##### variable citation: what data to store?

###### location of work
- database/
  - dictionary/
    - backend/: 
      - insert_sql/: python **and** data file(s)
        - data/
          - citation.xlsx: Unsure how to actually go about this... I think I will manually tag the zotero key to the fact i find for a variable

###### work: ERD

What is important?

- definition
- decision
- date of note
- open questions?
