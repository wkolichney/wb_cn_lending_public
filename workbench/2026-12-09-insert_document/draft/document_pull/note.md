# [wb doc api documenation](https://documents.worldbank.org/en/publication/documents-reports/api )


https://search.worldbank.org/api/v3/wds?format=json&qterm=wind%20turbine&fl=docdt,count


https://search.worldbank.org/api/v3/wds?format=json # base

https://search.worldbank.org/api/v3/wds?format=json&rows=1 # amount per query

https://search.worldbank.org/api/v3/wds?format=json&fl=   #pick your variables


os=0&rows=100 gives me documents 1-100

os=100&rows=100 gets documents 101–200.

os=200&rows=100 gets documents 201–300.

page = os / rows + 1


i want
- document_id: id
- document_name: display_title
- maj_doc_type: majdocty # pay more attention to this time
- doc_type: docty
- docdt: docdt
- project_id: projectid


https://search.worldbank.org/api/v3/wds?format=json&rows={}&os={}&fl=id,display_title,majdocty,docty,docdt,projectid

- I'll take pdfurl while i'm there, this call also provides that (pdfurl), guess i also want txturl and url

{'rows': 1,
 'os': 0,
 'page': 1,
 'total': 4,
 'documents': {'D1554264': {'id': '1554264',
   'docty': 'Staff Appraisal Report',
   'entityids': {'entityid': '000178830_98101903502729'},
   'docdt': '1961-08-31T04:00:00Z',
   'majdocty': 'Project Documents',
   'abstracts': {'cdata!': 'The Harbor ...'},
   'display_title': 'China - Harbor Dredging Project',
   'pdfurl': 'http://documents.worldbank.org/curated/en/342671468167053419/pdf/multi0page.pdf',
   'txturl': 'http://documents.worldbank.org/curated/en/342671468167053419/text/multi0page.txt',
   'projectid': 'P003658',
   'guid': '342671468167053419',
   'url': 'http://documents.worldbank.org/curated/en/342671468167053419'},
  'facets': {}}}


### step 1: Scoping

It kind looks like that for every project, you need to query for the project, giving you the total num of documents. Then, make a second pass with that # of documents for rows, scrape those rows

```python
data['total']
row = data['total'] #number of docs
url = f'https://search.worldbank.org/api/v3/wds?format=json&rows={row}&os={os}&projectid={project_id}&fl={var}'
response = r.get(url)
response.raise_for_status()
data = response.json()
data['documents'].pop("facets", None) # get rid of unneeded key
```
gets you # of docs for that project

```python
data['documents'].pop("facets", None)
```
This gets rid of none document keys from the dict

#### Side note: Facets: other types of queries, i think


  How to Retrieve Facets
All values found for a field across all documents returned for a query can be listed if the field is available as a facet.   The fields for which facets are requested are passed as a comma separated list with the “fct” parameter.  For example, the following lists all values for country and language (the “count_exat” and “lang_exact” fields) in an XML format. 

https://search.worldbank.org/api/v3/wds?format=xml&fct=count_exact,lang_exact&rows=0

Since no query is specified as a filter, all records are considered a match.  This request also requests no rows be returned with results to make locating the facet’s list of values easy to spot in the XML returned.  (The use of “rows” is documented in “How to Page Through Results” below.)

How to Page through Results
Two URL query string parameters control how large each returned page of matching records will be and where that page is in the overall set of results.   The number of records on a page is requested using the “rows” parameter.  Which record should start that page is requested with the “os” parameter.  The first record in the entire record set is referred to a record “0”.  So, to request the first page of results and request a page size of 20, you would send the following request:

https://search.worldbank.org/api/v3/wds?format=json&rows=20&os=0&fl=docty

There is no query in this example.  So all records are considered a match.  The document type field, “docty”, will also be returned for each result. 

To return records, 40 through 60 (equivalent to page 3 when the page size is 20), the following request would be sent:

https://search.worldbank.org/api/v3/wds?format=json&rows=20&os=40&fl=docty

The default value for rows is 10 and the default value for os is 0.   So to request the first page of results, using “os” is not required.  And if 10 results per page are enough, “rows” is not required. 

More Advanced Queries
When more than one query field appears in a query, all records must match the query given for each field.  For example, if “energy” is given as the value for the query parameter, “qterm”, and “water” is given as the value for “display_title”, then all records with a field containing the value “energy” whose title contains “water” will be returned.

https://search.worldbank.org/api/v3/wds?format=json&qterm=energy&display_title=water&fl=display_title&rows=20&os=100

The above query is also requesting 20 records starting at record 100, requesting records be returned in the JSON format and requesting that each record include the display_title field.

If the value of a field is usually a single number or code (or a list of numbers or codes) or if the field is an “_exact” field, then a query can be formed to match all records having any value in a list of values by separating those values with the separator, “%5E” (the character, “^”, encoded to safely appear in a URL).   The following requests all records whose country field lists either the Russian Federation or Armenia and whose language is Russian or French.   The first 10 results are requested along with facet values for country (“count_exact”) and language (“lang_exact”).  

https://search.worldbank.org/api/v3/wds?format=xml&fct=count_exact,lang_exact&rows=10&count_exact=Russian%20Federation^Armenia&lang_exact=Russian^French

Remember that the country field, and many other fields, can have more than one value.   So Armenia, for example, may appear listed with other countries for a record.  Because those records match, all its countries will also be among the countries listed for the country facet, “count_exact”.   So, while we queried for the Russian Federation and Armenia, other countries can be listed in the countries facet (“count_exact”). 

If a field is available as a facet and as a query parameter, you can use that field to query on one or more of the values listed for that facet.  The query above illustrates this for count_exact and lang_exact. 

Date Range Queries
To query for all documents newer than a specific date, you would use the “strdate” parameter.  To query for all documents older than a specific date, you would query with the “enddate” parameter.  The format for dates can be either “YYYY-MM-DD” or “MM-DD-YYYY”.  The following requests all procurement plans newer than January 1, 2018. 

https://search.worldbank.org/api/v3/wds?format=json&os=40&fl=docdt,docty&strdate=2018-01-01&docty_exact=Procurement+Plan

The following further restricts results to those older than March 30 of that year:

https://search.worldbank.org/api/v3/wds?format=json&os=40&fl=docdt,docty&strdate=2018-01-01&enddate=2018-03-30&docty_exact=Procurement+Plan

Sorting Results
By default, results are sorted by relevance when “qterm” is used.  Otherwise, results are sorted by document date in descending order.  

To sort by another field, you would pass its name with the “srt” parameter and specify an ascending sort by specifying “asc” as the value of the “order” parameter or specify a descending order by passing “desc”. 

To force a request in ascending order by document date, you would send the following request.  

https://search.worldbank.org/api/v3/wds?format=json&os=40&fl=docdt,docty&strdate=2018-01-01&enddate=2018-03-30&docty_exact=Procurement+Plan&sort=docdt&order=asc


### Step 2: collect documents

```python
documents_per_project = [] # we need a dictionary that goes like...
# {'id': [1,2,3], 'doc_name': ['a','b','c']}
# then we can easily use pd.DataFrame

for key, value in data['documents'].items(): #for the documents key, of the keys and values in that
    documents_per_project.append({ #make it a list of dictionaries
        'doc_id': value.get('id'), #on left side, make the key called x
        'doc_name': value.get('display_title'), #grab the values from the dict from the key listed on the right
        'doc_type': value.get('docty'),
        'maj_doc_type': value.get('majdocty'),
        'doc_date': value.get('docdt'),
        'project_id': value.get('projectid'),
        'pdfurl': value.get('pdfurl'),
        'txturl': value.get('txturl'),
        'url': value.get('url')
    })

docs_df = pd.DataFrame(documents_per_project) # make it a  df
```

### Step 3: Iterrating over projects

Step 2 was just for one project. how to do this over a list of projects? Answer: bunch of lists and dictionaries

### Why better than previous attempt

Previously, I tried to pull every single world bank document, then i filtered for what i had in the project database. This time, I queried the api based on what was in my project database. This better ensures we don't go over on offsets and rows and silently not pick up everything.

My previous attempt would also drop multi-project documents, as docs_df['project_id'].isin(valid_ids) would then not work for a list of projects within that one observation

I also skipped failed batches. I would retry 5 times, but then would just skip if it didn't work from there

