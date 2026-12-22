USE wb_proj_doc_slop;

-- one row per WB major-sector name (names change over time: FY17 - ..., (Historic)...)
CREATE TABLE IF NOT EXISTS sector_infra (
    major_sector_name VARCHAR(255) PRIMARY KEY,
    condensed_sector VARCHAR(100) NOT NULL,
    is_infra BOOLEAN NOT NULL
);
