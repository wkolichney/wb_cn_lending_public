```python
len(sector_df[sector_df['Major Sector'].notna()][
    'Major Sector'].unique())
```

Should be 12 because

https://openknowledge.worldbank.org/server/api/core/bitstreams/69d1b9a1-ba10-4883-9301-9f66ed24771f/content#page=22&zoom=100,140,93

only lists 12 major sectors, see contents section

```python
project_df.merge(sector_df[sector_df['Major Sector'].isna()],
                 left_on = 'project_id', right_on = 'Project ID')['status'].unique()
```

The only projects fitting this category are closed or dropped, so nothing harming the regression

They're null in the first place because I'm doing this:

```python
'(Historic)Sector not applicable' : ['', '']

'(Historic)Multisector' : ['', '']
```

I was too lazy to try fitting these to a major sector

Ooooooohhhh shit did i not export closed projects?

I don't even think i pulled status from the project api