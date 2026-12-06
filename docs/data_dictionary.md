# Data dictionary

Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized schema overviews are in [Armenian](hy/database.md) and [Russian](ru/database.md).

## Metadata and provenance

### `meta_document` (table, 114 rows)

Document records in the SRC catalogue. Missing English and Russian titles are filled by the translation pipeline.

| column | type | description |
|---|---|---|
| `document_id` | INTEGER |  |
| `group_id` | INTEGER |  |
| `type_id` | INTEGER |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `desc_hy` | VARCHAR |  |
| `desc_en` | VARCHAR |  |
| `desc_ru` | VARCHAR |  |
| `created_at` | TIMESTAMP WITH TIME ZONE |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE |  |

### `meta_file` (table, 114 rows)

Every downloadable source file with provenance, reporting period, size and SHA-256.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `source_lang` | VARCHAR |  |
| `url` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `family` | VARCHAR |  |
| `publication_year` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER | Last month covered by a monthly publication; NULL for annual inspection reports. |
| `is_current` | BOOLEAN |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `local_path` | VARCHAR |  |

### `meta_group` (table, 10 rows)

Current or archive publication groups returned by the SRC API.

| column | type | description |
|---|---|---|
| `group_id` | INTEGER |  |
| `type_id` | INTEGER |  |
| `publication_year` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `created_at` | TIMESTAMP WITH TIME ZONE |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE |  |

### `meta_language` (table, 3 rows)

Languages of the SRC website and of the consolidated database.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `site_code` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_native` | VARCHAR |  |

### `meta_page` (table, 3 rows)

Tax statistics section HTML pages, one per website language.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `section_id` | INTEGER |  |
| `url` | VARCHAR |  |
| `title` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `sha256` | VARCHAR |  |

### `meta_sheet` (table, 324 rows)

Every workbook sheet, its detected structure, cell counts and parsing result.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `sheet_name` | VARCHAR |  |
| `sheet_state` | VARCHAR |  |
| `sheet_type` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `source_rows` | INTEGER |  |
| `n_cells` | INTEGER |  |
| `numeric_cells` | INTEGER |  |
| `parsed_rows` | INTEGER |  |
| `target_table` | VARCHAR |  |
| `parse_status` | VARCHAR |  |

### `meta_type` (table, 2 rows)

Sections returned by the tax statistics API: controlled revenues and large taxpayer monitoring.

| column | type | description |
|---|---|---|
| `type_id` | INTEGER |  |
| `sequence` | INTEGER |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |

## Dimensions

### `dim_indicator` (table, 132 rows)

Trilingual indicators. indicator_id identifies a code/label variant; series_id links label variants over time.

| column | type | description |
|---|---|---|
| `indicator_id` | VARCHAR |  |
| `series_id` | VARCHAR | Stable time-series key based on the logical table, immediate parent label when applicable and canonical Armenian label. |
| `table_id` | VARCHAR |  |
| `indicator_code` | VARCHAR |  |
| `label_hy` | VARCHAR |  |
| `label_en` | VARCHAR |  |
| `label_ru` | VARCHAR |  |

### `dim_indicator_alias` (table, 3,601 rows)

Every original indicator spelling and code with its source row.

| column | type | description |
|---|---|---|
| `indicator_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `raw_code` | VARCHAR |  |
| `raw_label` | VARCHAR |  |

### `dim_legal_act` (table, 347 rows)

Legal act codebooks supplied in each annual inspection workbook.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `act_code` | INTEGER |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

### `dim_table` (table, 4 rows)

Logical table families: revenues, budget refunds and their structural (share) tables.

| column | type | description |
|---|---|---|
| `table_id` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `description` | VARCHAR |  |

### `dim_unit` (table, 4 rows)

Units of measure. Values are stored as published, without scaling.

| column | type | description |
|---|---|---|
| `unit_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `value_kind` | VARCHAR |  |

## Lossless source cells

### `raw_xlsx_cell` (table, 1,657,296 rows)

Lossless dump of every non-empty XLSX cell, including formula definitions, shared-formula relationships and source coordinates.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `cell_ref` | VARCHAR |  |
| `cell_type` | VARCHAR |  |
| `value_text` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `value_bool` | BOOLEAN |  |
| `formula` | VARCHAR |  |
| `formula_type` | VARCHAR | standard for an explicit formula, shared for a shared-formula master or follower. |
| `formula_ref` | VARCHAR | Cell range declared by a shared-formula master. |
| `formula_shared_index` | VARCHAR | OOXML shared-formula index linking followers to a master on the same sheet. |

## Revenue observations

### `revenue_observation` (table, 38,381 rows)

Long-format numeric observations from revenue, refund and structure tables. One row is one source numeric cell.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `table_id` | VARCHAR |  |
| `indicator_id` | VARCHAR |  |
| `period_year` | INTEGER |  |
| `period_start_month` | INTEGER |  |
| `period_end_month` | INTEGER |  |
| `period_type` | VARCHAR | month \| quarter \| ytd \| year. Start and end months are inclusive. |
| `measure` | VARCHAR | amount \| growth_pct \| share_fraction. Growth conventions differ between source layouts; values are not transformed. |
| `unit_code` | VARCHAR |  |
| `value` | DOUBLE |  |
| `source_header_hy` | VARCHAR |  |

## Inspection data

### `inspection_appeal` (table, 9,446 rows)

Appeal markers: tax commission (tax), unified inspection commission (inspection), or court (court).

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `appeal_code` | VARCHAR |  |

### `inspection_event` (table, 172,773 rows)

One source row per inspection, re-inspection or study event. Taxpayer attributes are filled down on continuation rows; raw cells remain unchanged.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `serial_no` | VARCHAR |  |
| `row_kind` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR | Official taxpayer name as published. Proper names are intentionally not machine-translated. |
| `legal_form_hy` | VARCHAR |  |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |
| `taxpayer_tin` | VARCHAR |  |
| `event_type_hy` | VARCHAR |  |
| `event_type_code` | VARCHAR |  |
| `reported_quantity` | DOUBLE | Quantity explicitly printed on this row (older layouts only); not filled down and not a general event count. |
| `start_date` | DATE |  |
| `end_date` | DATE |  |
| `start_raw` | VARCHAR |  |
| `end_raw` | VARCHAR |  |
| `basis_code` | VARCHAR |  |
| `legal_norms_raw` | VARCHAR |  |
| `appeal_raw` | VARCHAR |  |

### `inspection_legal_norm` (table, 198,094 rows)

Individual legal norms split from the source comma-separated list on each inspection row.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `norm_seq` | INTEGER |  |
| `norm_raw` | VARCHAR |  |
| `act_code` | INTEGER |  |

## Source notes

### `source_note` (table, 5,301 rows)

Trilingual titles, table headers, explanatory notes and chart captions; taxpayer names are not included.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `note_type` | VARCHAR |  |
| `note_hy` | VARCHAR |  |
| `note_en` | VARCHAR |  |
| `note_ru` | VARCHAR |  |

## Translations

### `translation` (table, 842 rows)

Versioned translation memory used for all trilingual dimensions and notes. Proper names are excluded.

| column | type | description |
|---|---|---|
| `text_id` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `ru` | VARCHAR |  |
| `method` | VARCHAR |  |
| `reviewed` | BOOLEAN |  |

## Data quality

### `qc_revenue_structure_total` (table, 2 rows)

Structure sheets whose published shares differ from 1 by more than 0.001.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `period_year` | INTEGER |  |
| `period_start_month` | INTEGER |  |
| `period_end_month` | INTEGER |  |
| `share_sum` | DOUBLE |  |

### `qc_revenue_ytd_difference` (table, 256 rows)

Published year-to-date values differing from the sum of monthly values by more than 0.01 source units; future placeholders are excluded.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `indicator_id` | VARCHAR |  |
| `period_year` | INTEGER |  |
| `period_end_month` | INTEGER |  |
| `unit_code` | VARCHAR |  |
| `ytd_value` | DOUBLE |  |
| `month_sum` | DOUBLE |  |
| `difference` | DOUBLE |  |

### `qc_summary` (table, 19 rows)

Data quality checks executed during every build.

| column | type | description |
|---|---|---|
| `check_name` | VARCHAR |  |
| `status` | VARCHAR |  |
| `details` | VARCHAR |  |

### `qc_unmapped_numeric_cell` (table, 3 rows)

Zero-only numeric source artifacts outside recognized period columns. Non-zero unmapped values abort the build.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `value` | DOUBLE |  |
| `reason` | VARCHAR |  |

## Views

### `v_inspection_event` (view, 172,773 rows)

Inspection events with taxpayer identifiers, translated categorical attributes and source lineage.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `sheet_index` | INTEGER |  |
| `sheet_name` | VARCHAR |  |
| `row_num` | INTEGER |  |
| `serial_no` | VARCHAR |  |
| `row_kind` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_tin` | VARCHAR |  |
| `legal_form_hy` | VARCHAR |  |
| `legal_form_en` | VARCHAR |  |
| `legal_form_ru` | VARCHAR |  |
| `event_type_code` | VARCHAR |  |
| `event_type_hy` | VARCHAR |  |
| `event_type_en` | VARCHAR |  |
| `event_type_ru` | VARCHAR |  |
| `reported_quantity` | DOUBLE |  |
| `start_date` | DATE |  |
| `end_date` | DATE |  |
| `start_raw` | VARCHAR |  |
| `end_raw` | VARCHAR |  |
| `basis_code` | VARCHAR |  |
| `legal_norms_raw` | VARCHAR |  |
| `appeal_raw` | VARCHAR |  |
| `source_url` | VARCHAR |  |

### `v_inspection_legal_norm` (view, 198,094 rows)

Legal norms cited in inspection reports with the trilingual legal-act codebook.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `reference_year` | INTEGER |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `norm_seq` | INTEGER |  |
| `norm_raw` | VARCHAR |  |
| `act_code` | INTEGER |  |
| `legal_act_hy` | VARCHAR |  |
| `legal_act_en` | VARCHAR |  |
| `legal_act_ru` | VARCHAR |  |
| `taxpayer_name_hy` | VARCHAR |  |
| `taxpayer_tin` | VARCHAR |  |
| `event_type_code` | VARCHAR |  |
| `start_date` | DATE |  |
| `end_date` | DATE |  |
| `source_url` | VARCHAR |  |

### `v_revenue_latest` (view, 7,007 rows)

One latest published value per logical indicator series, period, measure and unit; removes repeated monthly editions.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `publication_year` | INTEGER |  |
| `publication_reference_year` | INTEGER |  |
| `publication_reference_month` | INTEGER |  |
| `is_current` | BOOLEAN |  |
| `table_id` | VARCHAR |  |
| `table_name_hy` | VARCHAR |  |
| `table_name_en` | VARCHAR |  |
| `table_name_ru` | VARCHAR |  |
| `series_id` | VARCHAR |  |
| `indicator_id` | VARCHAR |  |
| `indicator_code` | VARCHAR |  |
| `indicator_hy` | VARCHAR |  |
| `indicator_en` | VARCHAR |  |
| `indicator_ru` | VARCHAR |  |
| `period_year` | INTEGER |  |
| `period_start_month` | INTEGER |  |
| `period_end_month` | INTEGER |  |
| `period_type` | VARCHAR |  |
| `period_start_date` | DATE |  |
| `period_end_date` | DATE |  |
| `measure` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `value` | DOUBLE |  |
| `source_header_hy` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `sheet_name` | VARCHAR |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `cell_ref` | VARCHAR |  |
| `document_title_hy` | VARCHAR |  |
| `document_title_en` | VARCHAR |  |
| `document_title_ru` | VARCHAR |  |
| `source_url` | VARCHAR |  |

### `v_revenue_observation` (view, 38,381 rows)

All published revenue/refund observations with trilingual labels, periods, units and source-cell lineage.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `publication_year` | INTEGER |  |
| `publication_reference_year` | INTEGER |  |
| `publication_reference_month` | INTEGER |  |
| `is_current` | BOOLEAN |  |
| `table_id` | VARCHAR |  |
| `table_name_hy` | VARCHAR |  |
| `table_name_en` | VARCHAR |  |
| `table_name_ru` | VARCHAR |  |
| `series_id` | VARCHAR |  |
| `indicator_id` | VARCHAR |  |
| `indicator_code` | VARCHAR |  |
| `indicator_hy` | VARCHAR |  |
| `indicator_en` | VARCHAR |  |
| `indicator_ru` | VARCHAR |  |
| `period_year` | INTEGER |  |
| `period_start_month` | INTEGER |  |
| `period_end_month` | INTEGER |  |
| `period_type` | VARCHAR |  |
| `period_start_date` | DATE |  |
| `period_end_date` | DATE |  |
| `measure` | VARCHAR |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `value` | DOUBLE |  |
| `source_header_hy` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `sheet_name` | VARCHAR |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `cell_ref` | VARCHAR |  |
| `document_title_hy` | VARCHAR |  |
| `document_title_en` | VARCHAR |  |
| `document_title_ru` | VARCHAR |  |
| `source_url` | VARCHAR |  |

### `v_sources` (view, 114 rows)

Complete source inventory with trilingual document titles, checksums and workbook counts.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `document_id` | INTEGER |  |
| `family` | VARCHAR |  |
| `publication_year` | INTEGER |  |
| `reference_year` | INTEGER |  |
| `reference_month` | INTEGER |  |
| `is_current` | BOOLEAN |  |
| `source_lang` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `url` | VARCHAR |  |
| `local_path` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `n_sheets` | BIGINT |  |
| `n_cells` | HUGEINT |  |

