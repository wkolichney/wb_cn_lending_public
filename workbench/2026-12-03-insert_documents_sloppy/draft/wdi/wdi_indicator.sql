USE wb_proj_doc_slop;

-- long format so any WDI series can be added without a schema change
CREATE TABLE IF NOT EXISTS wdi_indicator (
    iso3 CHAR(3) NOT NULL,
    year INT NOT NULL,
    indicator_code VARCHAR(50) NOT NULL,
    value DOUBLE,
    PRIMARY KEY (iso3, year, indicator_code),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);
