USE wb_proj_doc_draft;

SHOW TABLES;
SELECT * FROM project;

DROP TABLE project_document;
DROP TABLE document;

SELECT * FROM document;
SELECT * FROM project_document;


SELECT DISTINCT(maj_doc_type) FROM document;
-- Project Documents, Publications & Research, Board Documents, Publications; Publications & Research, Economic & Sector Work


-- document table
CREATE TABLE IF NOT EXISTS document (
    doc_id INT PRIMARY KEY NOT NULL,
    doc_name TEXT, -- called 'docna' in API
    doc_type VARCHAR(255), -- "called docty"
    maj_doc_type VARCHAR(255), -- called "majdocty"
    -- DATES --
    doc_date DATE, -- document date

    -- URLS --
    pdfurl VARCHAR(2048), -- URL to PDF version of document
    txturl VARCHAR(2048), -- URL to text version of document
    url VARCHAR(2048), -- URL to document page on WB website

    -- MISC --
    abstract TEXT
);

-- document-project many-to-many

CREATE TABLE IF NOT EXISTS project_document (
    doc_id INT NOT NULL,
    project_id VARCHAR(255) NOT NULL,
    
    PRIMARY KEY (doc_id, project_id),

    FOREIGN KEY (doc_id) REFERENCES document(doc_id),
    FOREIGN KEY (project_id) REFERENCES project(project_id)

);


