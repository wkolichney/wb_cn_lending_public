USE wb_proj_doc_slop;

-- long format, one row per project x sub-sector, straight from wb_project.xlsx "Sectors".
-- No FK on major_sector_name: unmapped major sectors are kept, they just have no is_infra.
CREATE TABLE IF NOT EXISTS project_sector (
    project_sector_id INT PRIMARY KEY AUTO_INCREMENT,
    project_id VARCHAR(255) NOT NULL,
    major_sector_name VARCHAR(255) NOT NULL,
    sector_name VARCHAR(255) NOT NULL,
    sector_percent DECIMAL(5,2),
    UNIQUE (project_id, major_sector_name, sector_name),
    FOREIGN KEY (project_id) REFERENCES project(project_id)
);
