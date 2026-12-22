USE wb_proj_doc;

USE wb_proj_doc_draft;

SHOW TABLES;

SELECT * FROM country_alternate;
SELECT DISTINCT(doc_type) FROM document;
SELECT * FROM document;

SELECT * FROM project_document;

SELECT * FROM country;
SELECT * FROM project;
SELECT * FROM project_sector;
SELECT * FROM major_sector;
SELECT * FROM china_fdi;
SELECT * FROM china_steel;
SELECT * FROM dac_oda;
SELECT * FROM ucdp_conflict;
SELECT * FROM dsa_credit;
SELECT * FROM credit_lookup;
SELECT * FROM trade_china;
SELECT * FROM un_voting;
SELECT * FROM vdem;
SELECT * FROM wb_indicator;
SELECT * FROM wb_indicator_value;
SELECT DISTINCT wb_ind.indicator_code FROM wb_indicator_value AS wb_val
JOIN wb_indicator AS wb_ind
ON wb_ind.indicator_code = wb_val.indicator_code;

SELECT * FROM document WHERE doc_name = 'NULL';

SELECT DISTINCT fdi_source_chn FROM china_fdi;

SELECT count(*) FROM project;