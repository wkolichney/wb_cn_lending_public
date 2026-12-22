USE wb_proj_doc_draft;

CREATE TABLE IF NOT EXISTS major_sector (
    major_sector_name VARCHAR(255) PRIMARY KEY,
    is_infra BOOLEAN
);

CREATE TABLE IF NOT EXISTS project_sector (
    project_sector_id INT PRIMARY KEY AUTO_INCREMENT,
    project_id VARCHAR(255),
    major_sector_name VARCHAR(255) NOT NULL,
    sub_sector VARCHAR(255), -- wb doesn't really call it sub sector, but rest of dev fin does.
    sector_percent INT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES project(project_id),
    FOREIGN KEY (major_sector_name) REFERENCES major_sector(major_sector_name)
);