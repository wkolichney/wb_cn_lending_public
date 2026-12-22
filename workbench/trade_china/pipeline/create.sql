USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- Levels only, current US$. The % of GDP is made in the export with
-- wb_indicator NY.GDP.MKTP.CD (current US$), never the constant-price GDP.
CREATE TABLE IF NOT EXISTS trade_china (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    exports_to_china_usd DOUBLE,   -- goods, FOB, reported by iso3; China = Mainland + HK + Macao
    imports_from_china_usd DOUBLE, -- goods, CIF, reported by iso3
    PRIMARY KEY (iso3, `year`),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);
