USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

-- global series: one row per year, no country
CREATE TABLE IF NOT EXISTS china_steel (
    `year` INT PRIMARY KEY NOT NULL,
    china_steel_mt DOUBLE NOT NULL, -- crude steel, million tonnes (World Steel Association via chinadata.live)
    world_steel_mt DOUBLE NOT NULL
);
