## SQL: Project export
```python
project_grain

```

## SQL: Project sector export

### Check 1: No duplicating project x major, no dupe project

```python
sector_df

# CHECK 1: one row per project x major (no duplicate majors after SUM)
n_rows = len(sector_df)
n_keys = len(sector_df[['project_id', 'major_sector_name']].drop_duplicates())
print(f"rows {n_rows} | distinct project x major {n_keys} | projects {sector_df['project_id'].nunique()}")
assert n_rows == n_keys, "duplicate project x major rows"
```
rows 41940 | distinct project x major 41940 | projects 23131

### Check 2: Projects not totalling to 100%
```python
# CHECK 2: projects whose sector % doesn't total 100
totals = sector_df.groupby('project_id')['major_sector_percent'].sum()
print(f"projects total != 100: {(totals != 100).sum()} of {len(totals)}")
print(totals[totals != 100].describe())          # under 100 = expected (dropped Multisector etc.)
print(totals[totals > 100].head(10))             # over 100 = data errors (R drops these)
project_sector_grain = pd.read_sql(query, engine)
```

```
projects total != 100: 6258 of 23131

project_id
P123706    122.0
P124268    105.0
P126452    151.0
P145335    125.0
P147402    126.0
P150481    153.0
P156012    112.0
P156505    125.0
P169051    101.0
P171248    102.0
```

### Check 3: # sector x project

```python
# CHECK 3: ranks are 1..n with no gaps
assert (sector_df.groupby('project_id')['sector_rank'].max()
        == sector_df.groupby('project_id').size()).all()
print(f"max sectors per project: {sector_df['sector_rank'].max()}")
```

```
max sectors per project: 9
```

### Check 4: sector % > 100 in our research window? 0 % projects? Somewhere in between?

```python
yr = pd.read_sql("SELECT project_id, YEAR(boardapprovaldate) AS yr FROM project", engine)
t = totals.rename('total').reset_index().merge(yr, on='project_id', how='left')
t['bucket'] = pd.cut(t['total'], [-1, 0, 99.5, 100.5, 1e9], labels=['0', '1-99', '100', '>100'])
t['in_window'] = t['yr'].between(2000, 2021)
print(pd.crosstab(t['bucket'], t['in_window'], margins=True))

no_sector = yr[~yr['project_id'].isin(sector_df['project_id'])]
print("no sector rows, in window:", no_sector['yr'].between(2000, 2021).sum(), "of", len(no_sector))
```

```
in_window  False   True    All
bucket                        
0           5901    115   6016
1-99           5    227    232
100         5138  11735  16873
>100           0     10     10
All        11044  12087  23131
no sector rows, in window: 63 of 5193
```
### Check 4: note

**63 projects not even in sector tab, within year scope**

**342 projects with less than 100% sector, 10 above 100%**

## SQL: Document Type and Date per project export

```
docs_df
```

### Check 1: Since we are intending to get first and last per document type per project, we shouldn't have more than 2 for this check
```python
docs_df.groupby(['project_id', 'doc_type']).size().max()   # should be <= 2
```

```
np.int64(2)
```


### Check 2: value counts per doc type, len of df vs unique # projects in df

```python
print(f"rows {len(docs_df)} | projects {docs_df['project_id'].nunique()}")
print(docs_df['doc_type'].value_counts())
```

```
rows 59953 | projects 16190
doc_type
Project Information Document                                14435
Implementation Status and Results Report                    13608
Procurement Plan                                            10796
Implementation Completion and Results Report                 9007
Project Appraisal Document                                   7078
Program Information Document                                 2895
Project Information and Integrated Safeguards Data Sheet     2134
```

### doc type note:

**This is before incorporating other PID document types as PID**


```
PID_TYPES = [
    'Project Information Document',
    'Project Information and Integrated Safeguards Data Sheet',
    'Program Information Document',
]
```

## SQL: Controls

```
wb_indicator_df
```

