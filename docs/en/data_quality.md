# Data quality

**English** | [Հայերեն](../hy/data_quality.md) | [Русский](../ru/data_quality.md)

Every build executes `sql/qc.sql` and stores the results in `qc_summary`. `ERROR` prevents the temporary database from replacing the previous result; `WARN` records a source anomaly or a remaining coverage issue that requires attention.

```sql
SELECT * FROM qc_summary ORDER BY check_name;
```

## Current build result

The build contains 114 files, 324 sheets, 1,657,296 raw cells, 38,381 revenue observations, 172,773 inspection event rows and 198,094 legal-norm rows. All sheets and periods are parsed, all non-empty supported dates and event types are resolved, and translation coverage is complete (0 missing labels).

The remaining warnings are preserved source characteristics, not build errors:

| result | count |
|---|---|
| rows with `start_date > end_date` | 61 |
| legal-norm references absent from the same-file codebook | 183 |
| norm items without a safely resolvable act code | 26 |
| published YTD/month-sum differences above 0.01 source units, including repeated editions | 256 |
| structure sheet-periods differing from 1 by more than 0.001 | 2 |
| zero-only cells outside recognized period columns | 3 |

## Checks

| check | purpose |
|---|---|
| source files and raw cells | non-empty input and normalized output |
| sheet cell counts | every raw cell is accounted for by `meta_sheet` |
| shared-formula links | every shared-formula group resolves to a master definition |
| unparsed sheets | every workbook sheet has a recognized target |
| revenue periods | valid month ranges and period types |
| revenue series uniqueness | one source cell per same-publication series, period, measure and unit |
| revenue YTD and structure arithmetic | published year-to-date versus monthly sums; shares versus 1, with detail tables |
| inspection event types/taxpayers/dates | unresolved categories, missing filled-down names and invalid dates |
| legal norm/act references | norms without a leading act code and codes absent from the same-file codebook |
| unmapped numeric cells | zero-only artifacts outside period columns; non-zero values stop the build |
| translation coverage | missing English/Russian labels in dimensions, documents and notes |

`qc_unmapped_numeric_cell` gives exact coordinates for the zero-only source artifacts. `meta_sheet` provides sheet-level cell and parsed-row counts for further reconciliation.

## Known source issues and interpretation risks

1. **Growth conventions differ.** Values around 100 in older tables and signed/small percentages in newer forms are both preserved as published in `growth_pct`. There is no automatic conversion to a common growth definition.
2. **Repeated and revised values.** Monthly files repeat prior periods. The raw fact table is an archive of publications, not a unique time series; use `v_revenue_latest` deliberately.
3. **Continuation rows in inspections.** Filling down taxpayer attributes makes rows analysable but does not turn each row into an official inspection count. The separate quantity field is retained only where printed.
4. **Legal norm codes are heterogeneous.** Appendix references and textual variants may not resolve to a simple numeric act code. The full `norm_raw` is retained even when `act_code` is null.
5. **Machine translation.** It can be inaccurate, especially in long legal explanations. Source Armenian text is always retained; core terminology can be manually overridden. Proper taxpayer names are not translated.
6. **Incomplete current year.** 2026 currently covers publications through October; do not compare it directly with complete years without labelling the period.
7. **No Russian/English source workbooks.** The website language switch does not provide separate translated files in this section. Trilingual labels in this repository are project-generated, not alternative SRC publications.

8. **Headline/type discrepancies in two inspection reports.** In 2020 the narrative reports 15,033 inspections, 28 re-inspections and 2,576 studies, while normalized source rows have 15,060, 0 and 2,577 respectively. In 2024 the corresponding narrative values are 6,520/15/13,560 and source-row values are 6,535/0/13,560. The total number of rows matches the narrative total in both years, but the type column contains no `վերստուգում` value. The database preserves row labels and does not infer re-inspections from the headline.

## Manual verification workflow

To verify a normalized revenue value, query `v_revenue_observation` for `file_id`, `sheet_name`, `cell_ref` and `source_url`, then open the same coordinate in the downloaded workbook. For an inspection event, use `file_id`, `sheet_index` and `row_num` to inspect all original cells in `raw_xlsx_cell`.

Before publishing an update, verify that file/checksum counts match the catalogue, all sheets are parsed, no non-zero unmapped cells exist, periods and dates are valid, and translation coverage is acceptable. The generated [inventory](inventory.md) is the per-file reconciliation list.
