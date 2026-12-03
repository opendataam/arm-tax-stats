# Data sources

**English** | [Հայերեն](../hy/sources.md) | [Русский](../ru/sources.md)

## Publisher and catalogue

The publisher is the State Revenue Committee of the Republic of Armenia (SRC). The collected section is [Tax statistics, id=127](https://src.am/am/taxStatisticsPage?id=127). The HTML is a Vue application: document links are not embedded in the page but are returned by `GET /{locale}/getTaxContent?typeId=...`.

The collector saves, for `am`, `ru` and `en`:

- the section HTML in `data/raw/pages/`;
- both API responses in `data/raw/api/`;
- types, publication groups, document records and downloadable files in `data/catalog/*.json`.

`typeId=2` is “Regarding revenues controlled by the RA SRC”. It currently returns current publications for 2026 and archive groups for 2018–2025. `typeId=1` is “Large Taxpayer Monitoring”; its current and archive content are empty in the collected snapshot. An empty subsection is not treated as a download error.

## Files and languages

There are 114 distinct files, all valid XLSX workbooks published with Armenian titles and paths. The Russian and English API responses repeat the same document identifiers but have no Russian or English file paths. Consequently:

- original files are collected once, without duplicating identical language-independent records;
- missing document titles and significant Armenian labels are translated by this project;
- `meta_file.source_lang` records the language of the original file, not the languages available in the consolidated views.

The 106 revenue publications cover January 2018–October 2026. Eight annual inspection reports cover 2018–2025; the 2025 report is listed in the 2026 publication group. `publication_year` and `reference_year` therefore remain separate fields.

## Provenance and integrity

Every `meta_file` contains the source URL, original filename, local path, publication/reference periods, byte size and SHA-256. Downloads are written to a temporary `.part` file, checked as ZIP/XLSX containers (including every ZIP member), and renamed only after validation. The build checks size and checksum again before parsing.

`meta_document`, `meta_group`, `meta_sheet` and `raw_xlsx_cell` provide a chain from a normalized value to the document, sheet and XLSX coordinate. Analytical views also expose `source_url`.

## Collection behaviour

The HTTP client identifies itself, uses timeouts, pauses between requests and retries network/server errors with backoff. Existing files with catalogue checksums are reused. A changed URL is downloaded again. No form submissions, authentication or administrative endpoints are used.

To refresh the source snapshot:

```bash
make catalog
make fetch
```

To inspect the exact API responses used for a build, start with `data/raw/api/hy_type_2.json` and `data/catalog/files.json`.
