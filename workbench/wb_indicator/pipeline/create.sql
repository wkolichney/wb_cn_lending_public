USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

CREATE TABLE IF NOT EXISTS wb_indicator (
    indicator_code VARCHAR(50) PRIMARY KEY NOT NULL,
    indicator_name VARCHAR(500),
    source_id INT NOT NULL -- WB API source: 2 = WDI, 3 = WGI
);

CREATE TABLE IF NOT EXISTS wb_indicator_value (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    indicator_code VARCHAR(50) NOT NULL,
    `value` DOUBLE NOT NULL, -- long table: no row = no value
    PRIMARY KEY (iso3, `year`, indicator_code),
    FOREIGN KEY (iso3) REFERENCES country(iso3),
    FOREIGN KEY (indicator_code) REFERENCES wb_indicator(indicator_code)
);
