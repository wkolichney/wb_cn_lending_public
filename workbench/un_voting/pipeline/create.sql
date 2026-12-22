USE wb_proj_doc_draft; -- switch to wb_proj_doc when promoting

CREATE TABLE IF NOT EXISTS un_voting (
    iso3 CHAR(3) NOT NULL,
    `year` INT NOT NULL,
    counterpart CHAR(3) NOT NULL, -- 'CHN' or 'USA'
    agree FLOAT NOT NULL,         -- share of UNGA votes where both voted the same, 0-1
    ideal_point_distance FLOAT,   -- |ideal point difference|; can be null when agree is not
    PRIMARY KEY (iso3, `year`, counterpart),
    FOREIGN KEY (iso3) REFERENCES country(iso3)
);
