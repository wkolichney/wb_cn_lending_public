USE wb_proj_doc;

SHOW TABLES;

SELECT * FROM country;

SELECT * FROM country_alternate;

SELECT * FROM democracy;

SELECT * FROM project;
SELECT * FROM project
WHERE boardapprovaldate IS NULL;

SELECT DISTINCT(envassesmentcategorycode) FROM project;