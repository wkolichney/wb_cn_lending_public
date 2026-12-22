# inserts + project regain
## 1.  insert vdem polity, formally replacing it from polity2
## 2. insert docs + proj sector info + all other variables
## 3. test against python r code
## ?. Write up
  - how many projects will be recovered (polity2, oil and gas replacement, etc)
  - how that https://worldpopulationreview.com/countries only have me 2026 data, seems to not have much country info
  - Time for r code edits

### steps
0. read these steps and provide time estimate how long to accomplish write up

1. edit .claude/claude.md to be more speedy but still respond in the way is has been (adhd). It should know about all the previous insert drafts. It should tell me the things i need to donwload
2. insert documents from dataset\import\api\look_wb_api_documents.xlsx
  - sanity check to see if it compares to what has existed before (using project_regression5 or 6, whatever is most easily available) dataset\export\old_regression\project_document_regression5.xlsx

3. insert other project-related variables (sector...) using the new project excel call

3.5. insert V-Dem v2x_polyarchy into democracy (replaces polity2)
  - check old insert in commit cfb025b first
  - count projects recovered vs polity2 (feeds write-up)

4. for variables, like trade as a % of GDP, 2 sentences on how the variable could be constructed

5. Don't "fix" "improper" usage of control variables in R, unless it mistakenly does a null fill. Get rid of bad null fills and include how that affects projects dropping

6. Do fix improper usage of control variables if the python insert did not properly take the right variable