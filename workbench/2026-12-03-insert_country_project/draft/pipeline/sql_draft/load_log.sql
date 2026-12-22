USE wb_proj_doc_draft;

CREATE TABLE IF NOT EXISTS load_log (
    load_id INT PRIMARY KEY AUTO_INCREMENT,
    `source` VARCHAR(50) NOT NULL,
    as_of_date DATE NOT NULL,
    source_file VARCHAR(500),
    row_count INT,
    loaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);