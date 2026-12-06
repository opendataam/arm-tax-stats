# Source workbook structures

**English** | [Հայերեն](../hy/files.md) | [Русский](../ru/files.md)

## Revenue and refund publications

Each monthly publication contains one or more numeric table types. All numeric observations retain their file, sheet, row and column coordinates.

### Amount tables: `revenues` and `refunds`

The main form reports revenues controlled by SRC. The second form reports amounts subject to compensation, refund or offset from the state budget. Older auxiliary sheet “Տեղեկանք 1.1” is mapped to the same logical `refunds` family.

Two layouts occur:

- older workbooks have a unit in each row (`Չափման միավոր`), usually million AMD for revenues and thousand AMD for refunds;
- newer forms `ՁևN1` and `ՁևN2` place the unit in the sheet heading and begin numeric data in column 3.

The first numeric column is the preceding year's January–December value. Subsequent columns contain individual months, year-to-date values and reported growth. Each value receives explicit `period_year`, inclusive start/end months and `period_type`:

| period type | meaning |
|---|---|
| `month` | one calendar month |
| `ytd` | January through the stated end month |
| `year` | January–December |
| `quarter` | calendar quarter, used by structure tables |

`measure` is `amount` for monetary values and `growth_pct` for growth cells. Growth is not recalculated: depending on the source layout it can be an index around 100 or percentage change. The original heading is in `source_header_hy`.

### Structure tables: `revenue_structure` and `refund_structure`

Monthly and quarterly chart sheets contain shares of tax types, state duty or refund categories. Layouts differ: older sheets have a label in column 2, while forms `ՁևN3`/`ՁևN4` also have an indicator code. They are normalized into the same observation table with:

- `measure = 'share_fraction'`;
- `unit_code = 'fraction'`;
- a month or quarter parsed from the column heading;
- values in the published 0–1 range, not multiplied by 100.

Chart captions and explanatory text are retained in `source_note`; chart images themselves are not data tables and are not embedded in DuckDB.

### Indicators and editions

`dim_indicator` distinguishes code/label variants. `series_id` is based on the logical table, the immediate parent's canonical Armenian label for child rows and the indicator's canonical Armenian label, so footnote markers and code-layout changes do not unnecessarily split a time series while identical labels under different parents remain distinct. `dim_indicator_alias` preserves every original spelling and source row.

Monthly workbooks repeat previous months and the previous annual value. Some forms also contain zero placeholders for future year-to-date columns; they remain source observations but are excluded from YTD arithmetic checks beyond the publication month. `v_revenue_observation` keeps all editions. `v_revenue_latest` selects the latest publication per series, period, measure and unit.

## Annual inspection reports

The main sheet has one row per inspection, re-inspection or study event and the following source fields:

- serial number;
- taxpayer name, legal form and taxpayer identification number (TIN);
- event type;
- quantity in older layouts;
- start and end dates;
- grounds for conducting the event;
- violated legal norms;
- appeal markers.

Older files use 11 columns and newer files 10 (the quantity column is removed). The parser detects the layout from the subheading rather than the workbook year.

### Continuation rows

Some older reports print several event dates for one taxpayer/type as separate rows, leaving name, TIN and type blank after the first row. In `inspection_event`, these attributes are filled down and `row_kind = 'continuation'`. `reported_quantity` remains only on the row where it was printed. The raw cells are never modified.

This means `count(*)` is a count of normalized event rows, not necessarily the official headline number of inspections. Use reported quantities and source methodology when reconstructing official totals.

### Dates

XLSX dates are numeric serials in most rows. They are converted with the Excel 1899-12-30 epoch to SQL `DATE`; `start_raw` and `end_raw` preserve the original representation. Common text date forms are also supported. Unparsed non-empty dates are counted by QC.

### Legal norms and appeals

The comma/semicolon-separated legal norm list is split into `inspection_legal_norm`. A leading numeric component is resolved through `dim_legal_act`, which comes from the second workbook sheet. `norm_raw` preserves each complete norm, including appendix references that do not fit a simple numeric code.

Appeal markers are expanded into `inspection_appeal`:

| source marker | `appeal_code` | meaning |
|---|---|---|
| `Հ` | `tax` | SRC appeal commission |
| `Տ` | `inspection` | unified appeal commission of inspection bodies |
| `Դ` | `court` | court |

Taxpayer names are official proper names and remain in Armenian. Legal forms, event types and legal-act names are translated.
