# 12/1/2026

## Issue0: Early audit

### Problem Statement:

**The 11/30/2026 reorganization (workbench/11_30_2026reorgnization/) moved the late november steps into archive/, and it is unclear where the final versions of the sql code are. This audit validates that data so final drafts are properly stored and are truly final drafts.**

### Implementation:

#### Step1: EDA

- store normal eda outputs (descriptive stats-like) in csv, with # as the key. 
- store definition data in database/dictionary/.

#### Step2: create validation code

#### Step3: create final draft code of noted database steps

#### Step4: validate data

#### Step5: Drop tables

#### Step6: Rerun final draft code

#### Step7: rerun validation

#### Step8: write up conclusion


## Issue1: EDA

### input

0. **sql tables**
  - country
  - country_alternate
  - democracy
  - project

1. **VDEM Democracy**
- "C:\Users\wkolichn\global_china_initiative\wb_cn_lending\attempt1\dataset\manual_import\V-Dem-CY-Core-v16_csv\V-Dem-CY-Core-v16"

2. **country_alternate file**
- "C:\Users\wkolichn\global_china_initiative\wb_cn_lending\attempt1\dataset\processed\country_alternate.csv"

3. **WB non-api projects**
- https://search.worldbank.org/api/v3/projects/all.xlsx



### check

#### 0. sql tables
  - country
    - 1. length of table
    - 2. num countries w/ real iso2 + iso3 values (not a #)
    - 3. num countries w/o real iso2 + iso3 values
    - 4. reason why w/o real iso3 for each country
  - country_alternate
    - 5. length of table
    - 6. every instance of iso3 has same values for iso2
    - 7. is every iso3 in country_alternate in country table?
      - 7a. if not, why?
  - democracy
    - 8. is every iso3 in country?
      - 8a. if not, why?
    - 9. year
      - 9a. what countries are missing what years?
    - 10. length of table
  - project
    - 11. length of table
    - 12. boardapprovaldate
      - 12a. by country
    - 13. closingdate
      - *why*?: used in r regression
      - *note*: not 100% sure used in r regression
      - 13a. by country
    - 14. lendprojectcost
      - *why*?: If good data availability, perhaps used for r regression
      - *note*: unsure if used in r regression. unsure what variable means. unsure if this variable should be used if not
      - 14a. by boardapprovaldate YYYY
      - 14b. by country
      - 14c. by country and boardapprovaldate YYYY
    - 15. envassesmentcategorycode
      - *why*?: used in r regression
      - *note*: is outdated rating system for project risk. Unsure year when outdated
      - 15a. by boardapprovaldate YYYY
      - 15b. meaning for each value
    - 16. iso3 (country analysis)
      - 16a. number of projects w/o real iso3 value
      - 16b. descriptive stats per other variables:
        - curr_ibrd_commitment
          - mean
          - median
          - mode
          - outlier
          - null
        - idacommamt
          - mean
          - median
          - mode
          - outlier
          - null
        - totalamt
          - mean
          - median
          - mode
          - outlier
          - null
        - grantamt
          - mean
          - median
          - mode
          - outlier
          - null
        - lendprojectcost
          - mean
          - median
          - mode
          - outlier
          - null
        - boardapprovaldate
          - mean
          - median
          - mode
          - outlier
          - null
        - closingdate
          - mean
          - median
          - mode
          - outlier
          - null
        - envassesmentcategorycode
          - count per each
          - count per each, by boardapprovaldate YYYY
          - null
    - 17. project_id
      - 17a. distinct? Yes or No

#### 1. VDEM Democracy

0. v2x_polyarchy
  - meaning
1. v2x_polyarchy_codelow
  - meaning
2. v2x_polyarchy_codehigh
  - meaning
3. v2x_polyarchy_sd
  - meaning


#### 2. country_alternate file

#### 3. WB non-api projects

### file

1. eda/look0.sql: used to develop variables to check for eda scoping

## Issue2: validation

### target

#### SQL tables

  - country
    - 1. length of table
    - 2. num countries w/ real iso2 + iso3 values (not a #)
    - 3. num countries w/o real iso2 + iso3 values
    - 4. reason why w/o real iso3 for each country
  - country_alternate
    - 5. length of table
    - 6. every instance of iso3 has same values for iso2
    - 7. is every iso3 in country_alternate in country table?
      - 7a. if not, why?
  - democracy
    - 8. is every iso3 in country?
      - 8a. if not, why?
    - 9. year
      - 9a. what countries are missing what years?
    - 10. length of table
  - project
    - 11. length of table
    - 12. boardapprovaldate
      - 12a. by country
    - 13. closingdate
      - *why*?: used in r regression
      - *note*: not 100% sure used in r regression
      - 13a. by country
    - 14. lendprojectcost
      - *why*?: If good data availability, perhaps used for r regression
      - *note*: unsure if used in r regression. unsure what variable means. unsure if this variable should be used if not
      - 14a. by boardapprovaldate YYYY
      - 14b. by country
      - 14c. by country and boardapprovaldate YYYY
    - 15. envassesmentcategorycode
      - *why*?: used in r regression
      - *note*: is outdated rating system for project risk. Unsure year when outdated
      - 15a. by boardapprovaldate YYYY
      - 15b. meaning for each value
    - 16. iso3 (country analysis)
      - 16a. number of projects w/o real iso3 value
      - 16b. descriptive stats per other variables:
        - curr_ibrd_commitment
          - mean
          - median
          - mode
          - outlier
          - null
        - idacommamt
          - mean
          - median
          - mode
          - outlier
          - null
        - totalamt
          - mean
          - median
          - mode
          - outlier
          - null
        - grantamt
          - mean
          - median
          - mode
          - outlier
          - null
        - lendprojectcost
          - mean
          - median
          - mode
          - outlier
          - null
        - boardapprovaldate
          - mean
          - median
          - mode
          - outlier
          - null
        - closingdate
          - mean
          - median
          - mode
          - outlier
          - null
        - envassesmentcategorycode
          - count per each
          - count per each, by boardapprovaldate YYYY
          - null
    - 17. project_id
      - 17a. distinct? Yes or No

#### VDEM Democracy

18. v2x_polyarchy: meaning - Not null
  - *why*?: setting baseline
19. v2x_polyarchy_codelow: meaning - Not null
  - *why*?: setting baseline
20. v2x_polyarchy_codehigh: meaning - Not null
  - *why*?: setting baseline
21. v2x_polyarchy_sd: meaning - Not null
  - *why*?: setting baseline


#### country_alternate file

22. ~csv.country_alternate.iso3 .isin(sql.country_alternate.iso3) 
  - *why*?: did i miss any countries in the insert?

23. csv.country_alternate.iso3 == dtype(int) ==  sql.country_alternate.iso3 == dtype(int)?
  - *why*?: did i accidentally make a fake iso3 when i could have used a real one?

24. ~csv.country_alternate.countryshortname .isin(sql.country_alternate.countryshortname)
  - *why*?: am i missing another country name version that I could be using?

25. ~sql.country_alternate.iso3 .isin(csv.country_alternate.iso3) 
  - *why*?: did i hallucinate any additional countries on sql insert?

26. ~sql.country_alternate.countryshortname .isin(csv.country_alternate.countryshortname)
  - *why*?: did i hallucinate any additional country names on sql insert?


#### WB non-api projects

27. ~xlsx.project.project_id .isin(sql.project.project_id)
  - *why*?: is this new excel file bringing new project ids?
28. ~sql.project.project_id .isin(xlsx.project.project_id)
  - *why*?: is this new excel file missing any project ids?
29. sql.project.{project_id}.{col} == xlsx.project.{project_id}.{col}?
  - *why*?: is this excel file going to change any values for projects?



### file


## Issue3: conclusion

### done


### where_edit

### to_do
