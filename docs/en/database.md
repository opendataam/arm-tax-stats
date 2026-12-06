# DuckDB database

**English** | [Հայերեն](../hy/database.md) | [Русский](../ru/database.md)

File: `data/arm_tax_stats.duckdb`. The build writes `data/arm_tax_stats.building.duckdb`, executes all parsing and quality checks, and atomically replaces the result only when no `ERROR` checks remain. The complete column reference is generated in [data_dictionary.md](../data_dictionary.md).

## Layers

1. **Provenance (`meta_*`)** — website languages/pages, API types/groups/documents, files and sheets.
2. **Lossless source (`raw_xlsx_cell`)** — every non-empty source cell, formula definitions and shared-formula relationships with XLSX coordinates.
3. **Dimensions (`dim_*`)** — logical tables, indicators and aliases, units and legal acts, with hy/en/ru labels.
4. **Normalized facts** — `revenue_observation`, `inspection_event`, `inspection_legal_norm`, `inspection_appeal`.
5. **Text and translations** — `source_note` and `translation`.
6. **Quality (`qc_*`)** — machine-readable checks and zero-only unmapped source artifacts.
7. **Views (`v_*`)** — joined trilingual data and a latest-edition revenue series.

```mermaid
erDiagram
    meta_document ||--o{ meta_file : document_id
    meta_file ||--o{ meta_sheet : file_id
    meta_sheet ||--o{ raw_xlsx_cell : file_sheet
    dim_table ||--o{ dim_indicator : table_id
    dim_indicator ||--o{ revenue_observation : indicator_id
    dim_unit ||--o{ revenue_observation : unit_code
    meta_file ||--o{ revenue_observation : file_id
    meta_file ||--o{ inspection_event : file_id
    inspection_event ||--o{ inspection_legal_norm : source_row
    inspection_event ||--o{ inspection_appeal : source_row
    dim_legal_act ||--o{ inspection_legal_norm : file_act
```

## Grain of the main tables

| table | one row = |
|---|---|
| `revenue_observation` | one numeric source cell: file × sheet × row × column, with indicator, period, measure and unit |
| `inspection_event` | one source event row, including continuation rows with normalized taxpayer attributes |
| `inspection_legal_norm` | one item split from the legal-norm list of an event row |
| `inspection_appeal` | one appeal body marked on an event row |
| `source_note` | one significant title/header/footnote/caption text cell |
| `translation` | one Armenian source string with English and Russian equivalents |

Primary keys use source coordinates, so repeated values in different publications are intentional and are not deduplicated in fact tables.

## Trilingual model

Armenian is the source language of the workbooks. English and Russian names are stored directly in dimensions, document metadata, notes and categorical inspection fields. Facts link to dimensions rather than duplicating translations for every value.

`translation` is built from `data/translations/labels.csv` and `overrides.csv`. `method` distinguishes Google machine translation from manual overrides; `reviewed` is a separate flag. Proper nouns such as taxpayer names are excluded by design.

Legal-act codebooks are keyed by `file_id` and `act_code`; names and translations are always joined within the same annual workbook.

To query Russian labels, select `indicator_ru`, `unit_ru`, `legal_act_ru`, etc.; for English select the corresponding `_en` columns. All three are available in the same view, avoiding separate language-specific fact tables.

## Latest editions

`v_revenue_latest` partitions by `series_id`, full period, measure and unit, then orders by publication reference year/month and document/file identifiers. It is a convenience view, not a claim that SRC applies a formal revision policy. Use `v_revenue_observation` when the publication itself matters or when analysing revisions.

## Portable Parquet and ZStandard snapshots

`make snapshot` exports every table and view to `data/parquet/<object>.parquet` and compresses the complete DuckDB file to `data/arm_tax_stats.duckdb.zst`. The manifest `data/parquet/manifest.json` records schemas, row counts, sizes and SHA-256 checksums. Every Parquet object is compared with its source using `EXCEPT ALL` in both directions; the compressed database is verified by streaming decompression.

```sql
SELECT * FROM read_parquet('data/parquet/v_revenue_latest.parquet') LIMIT 10;
```

To restore the working database, run `make clean && make decompress`. Decompression refuses to overwrite an existing file. The Parquet set is also packaged as `data/release/arm_tax_stats-parquet.zip`; ready-made artifacts are published in [GitHub Releases](https://github.com/opendataam/arm-tax-stats/releases). Raw sources, Parquet files and the compressed `.duckdb.zst` are tracked in git and mirrored in GitHub Releases. The uncompressed working DuckDB, temporary build files and release-staging archives are ignored.

## Example queries

```sql
-- Monthly and year-to-date controlled revenues in 2025, with Russian labels
SELECT period_type, period_start_month, indicator_ru, unit_ru, value
FROM v_revenue_latest
WHERE table_id = 'revenues' AND indicator_code = '1' AND period_year = 2025
ORDER BY period_type, period_start_month, measure;

-- Compare all published editions of one indicator/period
SELECT document_id, publication_reference_month, value, source_url
FROM v_revenue_observation
WHERE indicator_en = 'VAT' AND period_year = 2024
  AND period_type = 'month' AND period_start_month = 1
ORDER BY publication_reference_year, publication_reference_month;

-- Event rows by year and type
SELECT reference_year, event_type_code, count(*) AS source_rows
FROM v_inspection_event GROUP BY ALL ORDER BY 1, 2;

-- Legal acts cited in 2025
SELECT legal_act_en, count(*) AS norm_rows
FROM v_inspection_legal_norm
WHERE reference_year = 2025
GROUP BY ALL ORDER BY norm_rows DESC;

-- Trace an observation back to its original cell
SELECT file_id, sheet_name, cell_ref, source_url, value
FROM v_revenue_observation
WHERE document_id = 984 AND row_num = 8 AND col_num = 19;

-- Check translation and structural quality
SELECT * FROM qc_summary ORDER BY check_name;
```

## Units and numeric types

Values are `DOUBLE`, preserving the published numeric magnitude and avoiding display-format rounding by the pipeline. Dates are SQL `DATE`; TINs and indicator codes are strings to preserve leading zeros and punctuation. Units are explicit keys in `dim_unit`, not inferred from the magnitude.
