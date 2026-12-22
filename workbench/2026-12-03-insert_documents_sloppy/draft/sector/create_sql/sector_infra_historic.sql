USE wb_proj_doc_slop;

-- pre-2007 "(Historic)..." sub-sectors whose major sector mixes infra and non-infra.
-- Lookup order for is_infra: this table by sector_name first, then sector_infra by major_sector_name.
CREATE TABLE IF NOT EXISTS sector_infra_historic (
    sector_name VARCHAR(255) PRIMARY KEY,
    condensed_sector VARCHAR(100) NOT NULL,
    is_infra BOOLEAN NOT NULL,
    basis VARCHAR(255)
);
