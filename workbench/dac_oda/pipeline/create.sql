USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- One row per recipient-year: the OECD "Official donors" total, no summing.
CREATE TABLE IF NOT EXISTS dac_oda (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    oda_disb_usd_mn DOUBLE NOT NULL, -- ODA disbursements, current US$ millions; can be negative (net)
    PRIMARY KEY (iso3, `year`),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);
