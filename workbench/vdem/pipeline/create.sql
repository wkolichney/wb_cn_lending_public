USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- Replaces database/create_sql/democracy.sql (polyarchy only) and the old corruption table:
-- one V-Dem file -> one table.
CREATE TABLE IF NOT EXISTS vdem (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    v2x_polyarchy FLOAT, -- electoral democracy, 0-1
    v2x_libdem FLOAT,    -- liberal democracy, 0-1
    v2x_pubcorr FLOAT,   -- public sector corruption, 0-1, higher = more corrupt
    PRIMARY KEY (iso3, `year`),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);
