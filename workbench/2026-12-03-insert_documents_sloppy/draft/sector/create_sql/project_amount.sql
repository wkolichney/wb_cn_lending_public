USE wb_proj_doc_slop;

-- fields R needs that wb_project.xlsx lacks; source: WB projects API
CREATE TABLE IF NOT EXISTS project_amount (
    project_id VARCHAR(255) PRIMARY KEY,
    totalamt DECIMAL(20,2),
    lendprojectcost DECIMAL(20,2),
    FOREIGN KEY (project_id) REFERENCES project(project_id)
);
