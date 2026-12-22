USE wb_proj_doc_slop;

-- from wb_cn_lending_old/attempt1/database/create_sql/dsa_credit.sql, + UNIQUE(iso3, year).
-- Raw values only. Carry-forward of the last non-null year happens at export (carry_forward.py).
CREATE TABLE IF NOT EXISTS credit_lookup (
    credit_id INT PRIMARY KEY,
    s_p VARCHAR(25),
    moody VARCHAR(25),
    fitch VARCHAR(25)
);

CREATE TABLE IF NOT EXISTS dsa_credit (
    dsa_credit_id INT PRIMARY KEY AUTO_INCREMENT,
    iso3 CHAR(3) NOT NULL,
    year INT NOT NULL,
    dsa VARCHAR(250),
    credit_id INT,
    UNIQUE (iso3, year),
    FOREIGN KEY (iso3) REFERENCES country(iso3),
    FOREIGN KEY (credit_id) REFERENCES credit_lookup(credit_id)
);
