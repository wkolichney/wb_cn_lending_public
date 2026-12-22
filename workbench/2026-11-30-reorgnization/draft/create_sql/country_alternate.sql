USE wb_proj_doc_draft;

CREATE TABLE IF NOT EXISTS country_alternate (
	alternate_id INT PRIMARY KEY AUTO_INCREMENT NOT NULL,
    iso3 CHAR(3) NOT NULL, -- not na, we make a fake one using integer
    iso2 CHAR(2) NOT NULL, -- not na, we make a fake one using integer
    countryshortname VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL, -- not na, this is the unit of analysis
    UNIQUE KEY uq_alt_name (countryshortname),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);