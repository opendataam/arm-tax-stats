INSERT INTO qc_summary
SELECT 'source_files', 'OK', count(*) || ' files; ' || sum(size_bytes) || ' bytes' FROM meta_file;

INSERT INTO qc_summary
SELECT 'raw_cells', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' source cells' FROM raw_xlsx_cell;

INSERT INTO qc_summary
SELECT 'revenue_observations', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' observations' FROM revenue_observation;

INSERT INTO qc_summary
SELECT 'inspection_events', CASE WHEN count(*) > 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' events' FROM inspection_event;

INSERT INTO qc_summary
SELECT 'unparsed_sheets', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' sheets'
FROM meta_sheet WHERE parse_status <> 'parsed' OR target_table IS NULL;

INSERT INTO qc_summary
SELECT 'sheet_cell_counts', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' mismatches'
FROM meta_sheet s LEFT JOIN (
    SELECT file_id, sheet_index, count(*) AS n FROM raw_xlsx_cell GROUP BY ALL
) c USING (file_id, sheet_index)
WHERE s.n_cells <> coalesce(c.n, 0);

INSERT INTO qc_summary
WITH unresolved AS (
    SELECT DISTINCT s.file_id, s.sheet_index, s.formula_shared_index
    FROM raw_xlsx_cell s
    WHERE s.formula_type = 'shared'
      AND (s.formula_shared_index IS NULL OR NOT EXISTS (
          SELECT 1 FROM raw_xlsx_cell m
          WHERE m.file_id = s.file_id AND m.sheet_index = s.sheet_index
            AND m.formula_shared_index = s.formula_shared_index
            AND m.formula IS NOT NULL AND m.formula_ref IS NOT NULL
      ))
)
SELECT 'shared_formula_links', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' shared-formula groups without a master'
FROM unresolved;

INSERT INTO qc_summary
SELECT 'revenue_periods', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END, count(*) || ' invalid periods'
FROM revenue_observation
WHERE period_start_month NOT BETWEEN 1 AND 12 OR period_end_month NOT BETWEEN 1 AND 12
   OR period_start_month > period_end_month OR period_type NOT IN ('month', 'quarter', 'ytd', 'year');

INSERT INTO qc_summary
WITH collisions AS (
    SELECT o.file_id, i.series_id, o.period_year, o.period_start_month, o.period_end_month,
           o.period_type, o.measure, o.unit_code
    FROM revenue_observation o JOIN dim_indicator i USING (indicator_id)
    GROUP BY ALL
    HAVING count(*) > 1
)
SELECT 'revenue_series_collisions', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'ERROR' END,
       count(*) || ' same-publication groups with multiple source cells'
FROM collisions;

INSERT INTO qc_revenue_ytd_difference
WITH sums AS (
    SELECT y.file_id, y.sheet_index, y.row_num, y.indicator_id, y.period_year, y.period_end_month, y.unit_code,
           y.value AS ytd_value, sum(m.value) AS month_sum
    FROM revenue_observation y
    JOIN meta_file f USING (file_id)
    JOIN revenue_observation m ON m.file_id = y.file_id AND m.sheet_index = y.sheet_index AND m.row_num = y.row_num
       AND m.indicator_id = y.indicator_id AND m.period_year = y.period_year AND m.unit_code = y.unit_code
       AND m.measure = 'amount' AND m.period_type = 'month' AND m.period_start_month <= y.period_end_month
    WHERE y.measure = 'amount' AND y.period_type = 'ytd' AND y.period_end_month <= f.reference_month
    GROUP BY ALL
)
SELECT *, abs(ytd_value - month_sum) AS difference FROM sums
WHERE abs(ytd_value - month_sum) > 0.01;

INSERT INTO qc_summary
SELECT 'revenue_ytd_vs_months', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' differences > 0.01 source units; max ' || coalesce(round(max(difference), 3), 0)
FROM qc_revenue_ytd_difference;

INSERT INTO qc_revenue_structure_total
SELECT file_id, sheet_index, period_year, period_start_month, period_end_month, sum(value) AS share_sum
FROM revenue_observation WHERE measure = 'share_fraction'
GROUP BY ALL HAVING abs(sum(value) - 1) > 0.001;

INSERT INTO qc_summary
SELECT 'revenue_structure_sums', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' sheet-periods differing from 1 by > 0.001'
FROM qc_revenue_structure_total;

INSERT INTO qc_summary
SELECT 'inspection_date_order', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' rows with start_date after end_date'
FROM inspection_event WHERE start_date IS NOT NULL AND end_date IS NOT NULL AND start_date > end_date;

INSERT INTO qc_summary
SELECT 'unmapped_numeric_cells', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END,
       count(*) || ' zero-only artifacts retained in raw_xlsx_cell'
FROM qc_unmapped_numeric_cell;

INSERT INTO qc_summary
SELECT 'inspection_event_types', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END, count(*) || ' unresolved types'
FROM inspection_event WHERE event_type_code IS NULL;

INSERT INTO qc_summary
SELECT 'inspection_taxpayers', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END, count(*) || ' rows without taxpayer name'
FROM inspection_event WHERE taxpayer_name_hy IS NULL;

INSERT INTO qc_summary
SELECT 'inspection_dates', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END, count(*) || ' unparsed non-empty dates'
FROM inspection_event
WHERE (upper(coalesce(start_raw, '')) NOT IN ('', '-', 'NULL') AND start_date IS NULL)
   OR (upper(coalesce(end_raw, '')) NOT IN ('', '-', 'NULL') AND end_date IS NULL);

INSERT INTO qc_summary
SELECT 'legal_norm_act_codes', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END, count(*) || ' norms without act code'
FROM inspection_legal_norm WHERE act_code IS NULL;

INSERT INTO qc_summary
SELECT 'legal_act_references', CASE WHEN count(*) = 0 THEN 'OK' ELSE 'WARN' END, count(*) || ' references absent from the same-file codebook'
FROM inspection_legal_norm n LEFT JOIN dim_legal_act a ON a.file_id = n.file_id AND a.act_code = n.act_code
WHERE n.act_code IS NOT NULL AND a.act_code IS NULL;

INSERT INTO qc_summary
WITH missing AS (
    SELECT count(*) AS n FROM dim_indicator WHERE label_en IS NULL OR label_ru IS NULL
    UNION ALL SELECT count(*) FROM source_note WHERE note_en IS NULL OR note_ru IS NULL
    UNION ALL SELECT count(*) FROM meta_document WHERE title_hy IS NOT NULL AND (title_en IS NULL OR title_ru IS NULL)
    UNION ALL SELECT count(*) FROM dim_legal_act WHERE name_en IS NULL OR name_ru IS NULL
    UNION ALL SELECT count(*) FROM dim_table WHERE name_en IS NULL OR name_ru IS NULL
    UNION ALL SELECT count(*) FROM dim_unit WHERE name_en IS NULL OR name_ru IS NULL
    UNION ALL SELECT count(*) FROM meta_sheet WHERE title_hy ~ '[Ա-ֆև]' AND (title_en IS NULL OR title_ru IS NULL)
    UNION ALL SELECT count(DISTINCT legal_form_hy) FROM inspection_event
    WHERE legal_form_hy ~ '[Ա-ֆև]' AND legal_form_hy NOT IN ('-ում', '-ՈՒՄ') AND (legal_form_en IS NULL OR legal_form_ru IS NULL)
    UNION ALL SELECT count(DISTINCT e.event_type_hy) FROM inspection_event e
    LEFT JOIN translation t ON t.hy = e.event_type_hy
    WHERE e.event_type_hy IS NOT NULL AND (t.en IS NULL OR t.ru IS NULL)
)
SELECT 'translation_coverage', CASE WHEN sum(n) = 0 THEN 'OK' ELSE 'WARN' END, sum(n) || ' untranslated dimension/note rows'
FROM missing;
