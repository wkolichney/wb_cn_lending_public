USE wb_proj_doc_draft;



CREATE TABLE IF NOT EXISTS wb_condensed_sector (
	wb_condensed_sector_name VARCHAR(255) NOT NULL PRIMARY KEY,
    infrastructure BOOL
);

-- LOOKUP TABLE FOR MAJOR SECTORS --
CREATE TABLE IF NOT EXISTS major_sector_lookup (
    major_sector_code CHAR(3) PRIMARY KEY NOT NULL,
    major_sector_name VARCHAR(255),
    wb_condensed_sector_name VARCHAR(255),
    FOREIGN KEY (wb_condensed_sector_name) 
    REFERENCES wb_condensed_sector(wb_condensed_sector_name)
);

-- LOOKUP TABLE SECTOR --
CREATE TABLE IF NOT EXISTS proj_sector_lookup (
    sector_code CHAR(3) PRIMARY KEY NOT NULL,
    sector_name VARCHAR(255)
);


-- CHILD TABLE PROJECT - MAJOR SECTOR --
CREATE TABLE IF NOT EXISTS project_major_sector (
    project_major_sector_id INT PRIMARY KEY AUTO_INCREMENT,
    project_id VARCHAR(255) NOT NULL,     -- FK points UP to project
    major_sector_code CHAR(3) NOT NULL,   -- FK points to lookup
    FOREIGN KEY (project_id) REFERENCES project(project_id),
    FOREIGN KEY (major_sector_code) REFERENCES major_sector_lookup(major_sector_code)
);


-- CHILD TABLE PROJECT - SECTOR --
CREATE TABLE IF NOT EXISTS project_sector (
    project_sector_id INT PRIMARY KEY AUTO_INCREMENT,
    project_id VARCHAR(255) NOT NULL,     -- shortcut FK
    project_major_sector_id INT NOT NULL, -- FK points UP to project_major_sectors
    sector_code CHAR(3) NOT NULL,         -- FK points to lookup
    sector_percent DECIMAL(5, 2),         -- never seen anything other than yet
    FOREIGN KEY (project_id) REFERENCES project(project_id),
    FOREIGN KEY (project_major_sector_id) REFERENCES project_major_sectors(project_major_sector_id),
    FOREIGN KEY (sector_code) REFERENCES proj_sector_lookup(sector_code)
);

