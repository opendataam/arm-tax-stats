CREATE VIEW v_revenue_observation AS
SELECT o.file_id, f.document_id, f.publication_year, f.reference_year AS publication_reference_year,
       f.reference_month AS publication_reference_month, f.is_current,
       o.table_id, t.name_hy AS table_name_hy, t.name_en AS table_name_en, t.name_ru AS table_name_ru,
       i.series_id, o.indicator_id, i.indicator_code,
       i.label_hy AS indicator_hy, i.label_en AS indicator_en, i.label_ru AS indicator_ru,
       o.period_year, o.period_start_month, o.period_end_month, o.period_type,
       make_date(o.period_year, o.period_start_month, 1) AS period_start_date,
       (date_trunc('month', make_date(o.period_year, o.period_end_month, 1)) + INTERVAL '1 month' - INTERVAL '1 day')::DATE AS period_end_date,
       o.measure, o.unit_code, u.name_hy AS unit_hy, u.name_en AS unit_en, u.name_ru AS unit_ru,
       o.value, o.source_header_hy, o.sheet_index, s.sheet_name, o.row_num, o.col_num, c.cell_ref,
       d.title_hy AS document_title_hy, d.title_en AS document_title_en, d.title_ru AS document_title_ru,
       f.url AS source_url
FROM revenue_observation o
JOIN meta_file f USING (file_id)
JOIN meta_document d USING (document_id)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN dim_table t USING (table_id)
JOIN dim_indicator i USING (indicator_id)
JOIN dim_unit u USING (unit_code)
JOIN raw_xlsx_cell c USING (file_id, sheet_index, row_num, col_num);
COMMENT ON VIEW v_revenue_observation IS 'All published revenue/refund observations with trilingual labels, periods, units and source-cell lineage.';

CREATE VIEW v_revenue_latest AS
SELECT * EXCLUDE (publication_rank)
FROM (
    SELECT *, row_number() OVER (
        PARTITION BY series_id, period_year, period_start_month, period_end_month, period_type, measure, unit_code
        ORDER BY publication_reference_year DESC NULLS LAST, publication_reference_month DESC NULLS LAST,
                 document_id DESC, file_id DESC, sheet_index DESC, row_num DESC, col_num DESC
    ) AS publication_rank
    FROM v_revenue_observation
)
WHERE publication_rank = 1;
COMMENT ON VIEW v_revenue_latest IS 'One latest published value per logical indicator series, period, measure and unit; removes repeated monthly editions.';

CREATE VIEW v_inspection_event AS
SELECT e.file_id, f.document_id, f.reference_year, e.sheet_index, s.sheet_name, e.row_num,
       e.serial_no, e.row_kind, e.taxpayer_name_hy, e.taxpayer_tin,
       e.legal_form_hy, e.legal_form_en, e.legal_form_ru,
       e.event_type_code, e.event_type_hy, tt.en AS event_type_en, tt.ru AS event_type_ru,
       e.reported_quantity, e.start_date, e.end_date, e.start_raw, e.end_raw,
       e.basis_code, e.legal_norms_raw, e.appeal_raw, f.url AS source_url
FROM inspection_event e
JOIN meta_file f USING (file_id)
JOIN meta_sheet s USING (file_id, sheet_index)
LEFT JOIN translation tt ON tt.hy = e.event_type_hy;
COMMENT ON VIEW v_inspection_event IS 'Inspection events with taxpayer identifiers, translated categorical attributes and source lineage.';

CREATE VIEW v_inspection_legal_norm AS
SELECT n.file_id, f.reference_year, n.sheet_index, n.row_num, n.norm_seq, n.norm_raw, n.act_code,
       a.name_hy AS legal_act_hy, a.name_en AS legal_act_en, a.name_ru AS legal_act_ru,
       e.taxpayer_name_hy, e.taxpayer_tin, e.event_type_code, e.start_date, e.end_date, f.url AS source_url
FROM inspection_legal_norm n
JOIN meta_file f USING (file_id)
JOIN inspection_event e USING (file_id, sheet_index, row_num)
LEFT JOIN dim_legal_act a ON a.file_id = n.file_id AND a.act_code = n.act_code;
COMMENT ON VIEW v_inspection_legal_norm IS 'Legal norms cited in inspection reports with the trilingual legal-act codebook.';

CREATE VIEW v_sources AS
SELECT f.file_id, f.document_id, f.family, f.publication_year, f.reference_year, f.reference_month,
       f.is_current, f.source_lang, f.original_filename, f.ext, f.size_bytes, f.sha256, f.url, f.local_path,
       d.title_hy, d.title_en, d.title_ru,
       (SELECT count(*) FROM meta_sheet s WHERE s.file_id = f.file_id) AS n_sheets,
       (SELECT sum(s.n_cells) FROM meta_sheet s WHERE s.file_id = f.file_id) AS n_cells
FROM meta_file f JOIN meta_document d USING (document_id);
COMMENT ON VIEW v_sources IS 'Complete source inventory with trilingual document titles, checksums and workbook counts.';
