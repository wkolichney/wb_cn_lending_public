USE wb_proj_doc_draft;

CREATE TABLE IF NOT EXISTS project (
    project_id VARCHAR(255) PRIMARY KEY NOT NULL,
    project_name VARCHAR(500),
    iso3 CHAR(3),
    `status` VARCHAR(255),
    last_stage_reached_name VARCHAR(500),
    pdo TEXT,
    impagency VARCHAR(500),
    public_disclosure_date DATE,
    boardapprovaldate DATE,
    loan_effective_date DATE,
    closingdate DATE,
    curr_project_cost DECIMAL(20,2),
    curr_ibrd_commitment DECIMAL(20,2),
    idacommamt DECIMAL(20,2),
    grantamt DECIMAL(20,2),
    curr_total_commitment DECIMAL(20,2),
    borrower VARCHAR(500),
    lendinginstr VARCHAR(500),
    envassesmentcategorycode CHAR(1),
    esrc_ovrl_risk_rate CHAR(1),
    supplementprojectflg BOOLEAN,
    cons_serv_reqd_ind VARCHAR(500),
    proj_last_upd_date DATE,
    projectfinancialtype VARCHAR(500),
    FOREIGN KEY (iso3) REFERENCES country(iso3)  
);

SELECT COUNT(*) FROM project
WHERE iso3 IS NULL;
-- 306: Yugoslavia, former (157), OECS Countries (29), Central Asia (26), Taiwan, China (18), Western Balkans (17
