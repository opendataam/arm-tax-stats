# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project aims to follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Portable Parquet snapshots of every DuckDB table and view, with schemas, row counts, sizes and SHA-256 checksums in `data/parquet/manifest.json`, plus a redistributable ZIP package.
- ZStandard-compressed DuckDB artifacts, safe decompression and exact round-trip verification.
- `make snapshot` and `make decompress` commands, integrated into the full pipeline and trilingual documentation.
- GitHub Release data snapshots with the compressed DuckDB, Parquet ZIP, raw-source ZIP and `SHA256SUMS`.

### Changed

- Raw source files, compressed DuckDB and individual Parquet files are now tracked directly in git; only temporary build files and release-staging archives remain ignored.
- The uncompressed working DuckDB is no longer tracked; restore it locally with `make clean && make decompress` while keeping only `.duckdb.zst` in the repository.

## [data-2026-12-06] - 2026-12-06

### Fixed

- Parent-aware revenue series identities and build-blocking checks for same-publication series collisions.
- Per-file legal-act codebooks and same-file reference checks, preserving year-specific meanings of act codes.
- Shared-formula type, range and index metadata with master-link quality checks.
- Correct month/YTD alignment in all generated notebooks.

## [0.1.0]

### Added

- Reproducible collector for the Armenia State Revenue Committee tax-statistics section, including all three website locales, both API section types, source manifests, download validation and SHA-256 provenance.
- Collection of 114 XLSX publications: 106 controlled-revenue/refund publications and 8 annual inspection reports. The currently empty large-taxpayer-monitoring subsection is recorded in the catalogue.
- Streaming XLSX reader and parsers for revenue, refund, structure and inspection tables, including source periods, units, continuation rows, Excel dates, legal norms and appeal markers.
- DuckDB database with provenance metadata, trilingual dimensions, normalized observations, legal-act codebooks, source notes, latest-edition and analytical views, and a lossless copy of all 1,657,296 source cells.
- Armenian–English–Russian translation memory with 838 required source strings, 160 manual terminology overrides and explicit translation-method/review metadata.
- SQL quality checks covering source completeness, sheet parsing, periods, dates, event types, legal-act references, year-to-date arithmetic, structure totals and translation coverage.
- English, Armenian and Russian documentation, generated source inventories and a DuckDB data dictionary.
- Executable Jupyter notebooks in `docs/en/examples.ipynb`, `docs/hy/examples.ipynb` and `docs/ru/examples.ipynb`, with localized explanations, SQL examples, result tables, seven charts per notebook and source-cell lineage examples.
- Notebook generator, non-interactive execution with saved outputs, repository-local JupyterLab configuration and `make lab`, `make notebook` and `make notebooks-generate` commands.
- Reproducible `make install`, `make all`, `make build`, `make docs`, `make qc` and `make lint` workflows.
