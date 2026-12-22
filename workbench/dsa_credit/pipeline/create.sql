USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- 1 = AAA ... 22 = D. Commercial source (EIU): don't share the filled table.
CREATE TABLE IF NOT EXISTS credit_lookup (
    rating_id INT PRIMARY KEY NOT NULL,
    s_p VARCHAR(10),
    moody VARCHAR(10),
    fitch VARCHAR(10)
);

-- Two different things in one row: IMF/WB debt-distress risk (LIC-DSF countries only)
-- and an agency credit rating (rated countries only). Either can be NULL; NULL is not 0.
CREATE TABLE IF NOT EXISTS dsa_credit (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    dsa VARCHAR(20),   -- Low / Moderate / High / In debt distress
    rating_id INT,
    PRIMARY KEY (iso3, `year`),
    FOREIGN KEY (iso3) REFERENCES country(iso3),
    FOREIGN KEY (rating_id) REFERENCES credit_lookup(rating_id)
);
