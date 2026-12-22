USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- Active conflicts only: a country-year with no row here means NO conflict that year.
-- The export turns "no row" into 0, which is only safe because the loader refuses
-- to run if any borrower's UCDP name fails to match.
CREATE TABLE IF NOT EXISTS ucdp_conflict (
    conflict_id INT NOT NULL,
    `year` INT NOT NULL,
    iso3 CHAR(3) NOT NULL,
    incompatibility INT,      -- 1 territory, 2 government, 3 both
    intensity_level INT,      -- 1 = 25-999 battle deaths, 2 = 1,000+ (war)
    type_of_conflict INT,     -- 1 extrasystemic, 2 interstate, 3 intrastate, 4 internationalized intrastate
    PRIMARY KEY (conflict_id, `year`, iso3),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);
