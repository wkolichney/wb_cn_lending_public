CREATE DATABASE IF NOT EXISTS wb_proj_doc_draft; -- first table, so this also creates db
USE wb_proj_doc_draft;


CREATE TABLE IF NOT EXISTS country (
    iso3 CHAR(3) PRIMARY KEY NOT NULL,
    iso2 CHAR(2) UNIQUE NOT NULL,
    countryshortname VARCHAR(255),
    regionname VARCHAR(255)
);

SELECT * FROM country;
