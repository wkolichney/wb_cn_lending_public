USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- Replaces the old bilateral_fdi table (whose value column was misnamed "flow").
-- Columns changed 12/20/2026 (was fdi_stock_usd, fdi_source). If an old china_fdi exists,
-- DROP TABLE china_fdi first: CREATE TABLE IF NOT EXISTS won't change it (main.py checks).
-- One row per borrower-year where ANY of Mainland / HK / Macao has a value. 2009+ only.
-- All values: inward FDI POSITION (a stock, not a flow), net, US$. Host-reported if present,
-- else derived from the counterpart's report.
CREATE TABLE IF NOT EXISTS china_fdi (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    fdi_stock_chn_hkg_mac_usd DOUBLE NULL,       -- Mainland + HK + Macao, summed over those with a value;
                                                 -- NULL when Mainland and HK are both missing (Macao alone)
    fdi_source_chn_hkg_mac VARCHAR(10) NULL,     -- 'reported' (host), 'derived' (counterpart side), 'mixed'; NULL with the value
    fdi_chn_hkg_mac_missing VARCHAR(11) NULL,    -- counterparts with no value, e.g. 'CHN' or 'HKG+MAC'; NULL = all three
    fdi_stock_chn_usd DOUBLE NULL,               -- Mainland only; NULL when Mainland has no value
    fdi_source_chn VARCHAR(10) NULL,             -- 'reported' or 'derived'; NULL with the value
    PRIMARY KEY (iso3, `year`),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);

