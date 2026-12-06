CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    site_code VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL
);
COMMENT ON TABLE meta_language IS 'Languages of the SRC website and of the consolidated database.';

CREATE TABLE meta_page (
    lang VARCHAR PRIMARY KEY,
    section_id INTEGER NOT NULL,
    url VARCHAR NOT NULL,
    title VARCHAR,
    fetched_at TIMESTAMPTZ NOT NULL,
    sha256 VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'Tax statistics section HTML pages, one per website language.';

CREATE TABLE meta_type (
    type_id INTEGER PRIMARY KEY,
    sequence INTEGER,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR
);
COMMENT ON TABLE meta_type IS 'Sections returned by the tax statistics API: controlled revenues and large taxpayer monitoring.';

CREATE TABLE meta_group (
    group_id INTEGER PRIMARY KEY,
    type_id INTEGER NOT NULL,
    publication_year INTEGER,
    is_archive BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
COMMENT ON TABLE meta_group IS 'Current or archive publication groups returned by the SRC API.';

CREATE TABLE meta_document (
    document_id INTEGER PRIMARY KEY,
    group_id INTEGER NOT NULL,
    type_id INTEGER NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    desc_hy VARCHAR,
    desc_en VARCHAR,
    desc_ru VARCHAR,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
COMMENT ON TABLE meta_document IS 'Document records in the SRC catalogue. Missing English and Russian titles are filled by the translation pipeline.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    document_id INTEGER NOT NULL,
    source_lang VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    original_filename VARCHAR NOT NULL,
    ext VARCHAR NOT NULL,
    family VARCHAR NOT NULL,
    publication_year INTEGER,
    reference_year INTEGER,
    reference_month INTEGER,
    is_current BOOLEAN NOT NULL,
    size_bytes BIGINT,
    sha256 VARCHAR,
    downloaded_at TIMESTAMPTZ,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_file IS 'Every downloadable source file with provenance, reporting period, size and SHA-256.';
COMMENT ON COLUMN meta_file.reference_month IS 'Last month covered by a monthly publication; NULL for annual inspection reports.';

CREATE TABLE meta_sheet (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    sheet_name VARCHAR NOT NULL,
    sheet_state VARCHAR NOT NULL,
    sheet_type VARCHAR NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    source_rows INTEGER NOT NULL,
    n_cells INTEGER NOT NULL,
    numeric_cells INTEGER NOT NULL,
    parsed_rows INTEGER NOT NULL,
    target_table VARCHAR,
    parse_status VARCHAR NOT NULL,
    PRIMARY KEY (file_id, sheet_index)
);
COMMENT ON TABLE meta_sheet IS 'Every workbook sheet, its detected structure, cell counts and parsing result.';

CREATE TABLE raw_xlsx_cell (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    cell_ref VARCHAR NOT NULL,
    cell_type VARCHAR,
    value_text VARCHAR,
    value_number DOUBLE,
    value_bool BOOLEAN,
    formula VARCHAR,
    formula_type VARCHAR,
    formula_ref VARCHAR,
    formula_shared_index VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE raw_xlsx_cell IS 'Lossless dump of every non-empty XLSX cell, including formula definitions, shared-formula relationships and source coordinates.';
COMMENT ON COLUMN raw_xlsx_cell.formula_type IS 'standard for an explicit formula, shared for a shared-formula master or follower.';
COMMENT ON COLUMN raw_xlsx_cell.formula_ref IS 'Cell range declared by a shared-formula master.';
COMMENT ON COLUMN raw_xlsx_cell.formula_shared_index IS 'OOXML shared-formula index linking followers to a master on the same sheet.';

CREATE TABLE dim_table (
    table_id VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    description VARCHAR
);
COMMENT ON TABLE dim_table IS 'Logical table families: revenues, budget refunds and their structural (share) tables.';

CREATE TABLE dim_indicator (
    indicator_id VARCHAR PRIMARY KEY,
    series_id VARCHAR NOT NULL,
    table_id VARCHAR NOT NULL,
    indicator_code VARCHAR,
    label_hy VARCHAR NOT NULL,
    label_en VARCHAR,
    label_ru VARCHAR
);
COMMENT ON TABLE dim_indicator IS 'Trilingual indicators. indicator_id identifies a code/label variant; series_id links label variants over time.';
COMMENT ON COLUMN dim_indicator.series_id IS 'Stable time-series key based on the logical table, immediate parent label when applicable and canonical Armenian label.';

CREATE TABLE dim_indicator_alias (
    indicator_id VARCHAR NOT NULL,
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    raw_code VARCHAR,
    raw_label VARCHAR NOT NULL,
    PRIMARY KEY (indicator_id, file_id, sheet_index, row_num)
);
COMMENT ON TABLE dim_indicator_alias IS 'Every original indicator spelling and code with its source row.';

CREATE TABLE dim_unit (
    unit_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    value_kind VARCHAR NOT NULL
);
COMMENT ON TABLE dim_unit IS 'Units of measure. Values are stored as published, without scaling.';

CREATE TABLE revenue_observation (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    table_id VARCHAR NOT NULL,
    indicator_id VARCHAR NOT NULL,
    period_year INTEGER NOT NULL,
    period_start_month INTEGER NOT NULL,
    period_end_month INTEGER NOT NULL,
    period_type VARCHAR NOT NULL,
    measure VARCHAR NOT NULL,
    unit_code VARCHAR NOT NULL,
    value DOUBLE NOT NULL,
    source_header_hy VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE revenue_observation IS 'Long-format numeric observations from revenue, refund and structure tables. One row is one source numeric cell.';
COMMENT ON COLUMN revenue_observation.period_type IS 'month | quarter | ytd | year. Start and end months are inclusive.';
COMMENT ON COLUMN revenue_observation.measure IS 'amount | growth_pct | share_fraction. Growth conventions differ between source layouts; values are not transformed.';

CREATE TABLE inspection_event (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    serial_no VARCHAR,
    row_kind VARCHAR NOT NULL,
    taxpayer_name_hy VARCHAR,
    legal_form_hy VARCHAR,
    legal_form_en VARCHAR,
    legal_form_ru VARCHAR,
    taxpayer_tin VARCHAR,
    event_type_hy VARCHAR,
    event_type_code VARCHAR,
    reported_quantity DOUBLE,
    start_date DATE,
    end_date DATE,
    start_raw VARCHAR,
    end_raw VARCHAR,
    basis_code VARCHAR,
    legal_norms_raw VARCHAR,
    appeal_raw VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num)
);
COMMENT ON TABLE inspection_event IS 'One source row per inspection, re-inspection or study event. Taxpayer attributes are filled down on continuation rows; raw cells remain unchanged.';
COMMENT ON COLUMN inspection_event.reported_quantity IS 'Quantity explicitly printed on this row (older layouts only); not filled down and not a general event count.';
COMMENT ON COLUMN inspection_event.taxpayer_name_hy IS 'Official taxpayer name as published. Proper names are intentionally not machine-translated.';

CREATE TABLE dim_legal_act (
    file_id VARCHAR NOT NULL,
    act_code INTEGER NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    PRIMARY KEY (file_id, act_code)
);
COMMENT ON TABLE dim_legal_act IS 'Legal act codebooks supplied in each annual inspection workbook.';

CREATE TABLE inspection_legal_norm (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    norm_seq INTEGER NOT NULL,
    norm_raw VARCHAR NOT NULL,
    act_code INTEGER,
    PRIMARY KEY (file_id, sheet_index, row_num, norm_seq)
);
COMMENT ON TABLE inspection_legal_norm IS 'Individual legal norms split from the source comma-separated list on each inspection row.';

CREATE TABLE inspection_appeal (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    appeal_code VARCHAR NOT NULL,
    PRIMARY KEY (file_id, sheet_index, row_num, appeal_code)
);
COMMENT ON TABLE inspection_appeal IS 'Appeal markers: tax commission (tax), unified inspection commission (inspection), or court (court).';

CREATE TABLE source_note (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    note_type VARCHAR NOT NULL,
    note_hy VARCHAR NOT NULL,
    note_en VARCHAR,
    note_ru VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE source_note IS 'Trilingual titles, table headers, explanatory notes and chart captions; taxpayer names are not included.';

CREATE TABLE translation (
    text_id VARCHAR PRIMARY KEY,
    hy VARCHAR NOT NULL,
    en VARCHAR,
    ru VARCHAR,
    method VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE
);
COMMENT ON TABLE translation IS 'Versioned translation memory used for all trilingual dimensions and notes. Proper names are excluded.';

CREATE TABLE qc_revenue_ytd_difference (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    indicator_id VARCHAR NOT NULL,
    period_year INTEGER NOT NULL,
    period_end_month INTEGER NOT NULL,
    unit_code VARCHAR NOT NULL,
    ytd_value DOUBLE NOT NULL,
    month_sum DOUBLE NOT NULL,
    difference DOUBLE NOT NULL,
    PRIMARY KEY (file_id, sheet_index, row_num, period_end_month, unit_code)
);
COMMENT ON TABLE qc_revenue_ytd_difference IS 'Published year-to-date values differing from the sum of monthly values by more than 0.01 source units; future placeholders are excluded.';

CREATE TABLE qc_revenue_structure_total (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    period_year INTEGER NOT NULL,
    period_start_month INTEGER NOT NULL,
    period_end_month INTEGER NOT NULL,
    share_sum DOUBLE NOT NULL,
    PRIMARY KEY (file_id, sheet_index, period_year, period_start_month, period_end_month)
);
COMMENT ON TABLE qc_revenue_structure_total IS 'Structure sheets whose published shares differ from 1 by more than 0.001.';

CREATE TABLE qc_unmapped_numeric_cell (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    value DOUBLE NOT NULL,
    reason VARCHAR NOT NULL,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE qc_unmapped_numeric_cell IS 'Zero-only numeric source artifacts outside recognized period columns. Non-zero unmapped values abort the build.';

CREATE TABLE qc_summary (
    check_name VARCHAR PRIMARY KEY,
    status VARCHAR NOT NULL,
    details VARCHAR
);
COMMENT ON TABLE qc_summary IS 'Data quality checks executed during every build.';
