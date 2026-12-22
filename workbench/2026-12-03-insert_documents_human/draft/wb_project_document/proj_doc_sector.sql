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


-- not doing doc_theme_lookup: lookup table for themes, which are used in the doc_theme table

-- not doing doc_sector_lookup, which are used in the doc_sector table

-- not doing doc_sub_sector_lookup


-- CHILD TABLE PROJECT - MAJOR SECTOR --
CREATE TABLE IF NOT EXISTS project_major_sectors (
    project_major_sector_id INT PRIMARY KEY AUTO_INCREMENT,
    project_id VARCHAR(255) NOT NULL,     -- FK points UP to project
    major_sector_code CHAR(3) NOT NULL,   -- FK points to lookup
    FOREIGN KEY (project_id) REFERENCES project(project_id),
    FOREIGN KEY (major_sector_code) REFERENCES major_sector_lookup(major_sector_code)
);


-- CHILD TABLE PROJECT - SECTOR --
CREATE TABLE IF NOT EXISTS project_sectors (
    project_sector_id INT PRIMARY KEY AUTO_INCREMENT,
    project_id VARCHAR(255) NOT NULL,     -- shortcut FK
    project_major_sector_id INT NOT NULL, -- FK points UP to project_major_sectors
    sector_code CHAR(3) NOT NULL,         -- FK points to lookup
    sector_percent DECIMAL(5, 2),         -- never seen anything other than yet
    FOREIGN KEY (project_id) REFERENCES project(project_id),
    FOREIGN KEY (project_major_sector_id) REFERENCES project_major_sectors(project_major_sector_id),
    FOREIGN KEY (sector_code) REFERENCES proj_sector_lookup(sector_code)
);

-- not doing impagency
-- not doing borrower

-- one to many relationship (a project can have many documents)
CREATE TABLE IF NOT EXISTS documents (
    document_id INT PRIMARY KEY NOT NULL,
    document_name VARCHAR(255), -- called 'docna' in API
    document_type VARCHAR(255), -- "called docty"
    -- prdln VARCHAR(255), -- Something about "Product line (lending)" - unsure what means
    -- idgaf lndinstr VARCHAR(255), -- lending instrument. API allows for one-to-many, but never seen more than one

    -- DATES --
    docdt DATE, -- document date
    -- idgaf datestored DATE, -- date stored in database (assuming, no documentation)
    -- idgaf disclosure_date DATE, -- "disclosure date", but not sure what this means
    -- idgaf last_modified_date DATE,

    -- URLS --
    -- idgaf pdfurl VARCHAR(255), -- URL to PDF version of document
    -- idgaf txturl VARCHAR(255), -- URL to text version of document
    -- idgaf url VARCHAR(255), -- URL to document page on WB website

    -- MISC --
    -- idgaf maj_document_type VARCHAR(255) 
    -- idgaf disclstat VARCHAR(255), -- disclosure status
    -- idgaf versiontype VARCHAR(255), -- unsure meaning
    -- prdln_exact VARCHAR(255) -- I dont think i need because ive never seen a difference with this and prdln, but could be wrong

    -- CITATION LIKE --
    -- idgaf author VARCHAR(255), -- in API, they give room for this to be a one-to-many relationship, but never seen more than one author
    -- idgaf security_class VARCHAR(255), -- "seccl" in API. WB misspelled "security" as "seurity" in documentation - lol
    -- idgaf lang VARCHAR(255),
    -- idgaf repnb VARCHAR(255), -- report number
    -- idgaf volnb INT, -- volume number
    -- idgaf display_title VARCHAR(255), -- title + volume name
    -- idgaf chronical_docm_id VARCHAR(255), -- Alternate document ID
    -- idgaf guid VARCHAR(255), -- Alternate document ID
    -- idgaf owner VARCHAR(255), -- Owning unit in the Bank

    -- available_in VARCHAR(255) - seems useless cuz of lang
    -- FOREIGN KEYS --
    project_id VARCHAR(255),
    FOREIGN KEY (project_id) REFERENCES project(project_id)
);

CREATE TABLE IF NOT EXISTS wb_condensed_sector (
	wb_condensed_sector_name VARCHAR(255) NOT NULL PRIMARY KEY,
    infrastructure BOOL
);