USE wb_proj_doc_slop;

-- database/create_sql/democracy.sql + the 3 uncertainty columns from the 12/1 audit (items 18-21)
CREATE TABLE IF NOT EXISTS democracy (
 vdem_id INT PRIMARY KEY AUTO_INCREMENT,
 iso3 CHAR(3) NOT NULL,
 year INT NOT NULL,
 v2x_polyarchy FLOAT,
 v2x_polyarchy_codelow FLOAT,
 v2x_polyarchy_codehigh FLOAT,
 v2x_polyarchy_sd FLOAT,
 UNIQUE (iso3, year),
 FOREIGN KEY (iso3) REFERENCES country(iso3)
);
