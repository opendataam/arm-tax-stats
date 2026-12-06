# Armenia tax statistics: SRC data in DuckDB

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, trilingual [DuckDB](https://duckdb.org/) database and documentation for the tax statistics published by the State Revenue Committee of the Republic of Armenia (SRC) in the [Tax statistics section](https://src.am/am/taxStatisticsPage?id=127).

The current catalogue contains **114 XLSX files**: 106 publications on controlled revenues and budget refunds (2018–2026) and 8 annual reports on inspections, re-inspections and studies (2018–2025). The built database contains **1,657,296 source cells**, **38,381 revenue observations**, **172,773 inspection event rows** and **7,007 latest-edition revenue rows**, with complete English/Russian label coverage. The website has Armenian, Russian and English interfaces, but all files currently linked in this section are Armenian. The empty “Large Taxpayer Monitoring” subsection is recorded in the source manifests.

## Deliverables

- `data/arm_tax_stats.duckdb` — consolidated database with normalized observations, trilingual labels, source notes and a lossless copy of every source cell;
- `data/raw/` — original HTML pages, API responses and all downloaded XLSX files;
- `data/catalog/` — versioned JSON manifests with source URLs, periods, file sizes and SHA-256 checksums;
- `data/translations/` — persistent Armenian–English–Russian translation memory and manually curated terminology overrides;
- `docs/` — documentation in English, Armenian and Russian, plus generated inventories and a data dictionary.

## Build

Python 3.10+ is required. `make install` uses `uv` when available and otherwise creates a standard virtual environment.

```bash
make install
make all       # catalogue → download → build → translate → final build → docs → notebooks → snapshot
make qc        # show the quality checks stored in qc_summary
```

The first build discovers labels that require translation. The `translate` step uses the public Google Translate endpoint for missing strings, without credentials, and saves every result in `data/translations/labels.csv`. Subsequent builds are local and do not call the translation service. To refresh the translation manifest without network access:

```bash
PYTHONPATH=src .venv/bin/python -m arm_tax_stats translate --offline
make build
```

Manual terminology belongs in `data/translations/overrides.csv`; it takes precedence over machine translation. Machine translations are marked in `translation.method` and are not represented as human-reviewed.

To rebuild from an already collected snapshot without touching SRC or the translation service, run `make build && make docs`.

## Parquet and ZStandard snapshots

To create a portable snapshot of the current database, run:

```bash
make snapshot
```

This produces:

- `data/parquet/<object>.parquet` — every table and view as a separate Parquet file, using Parquet's ZStandard compression;
- `data/parquet/manifest.json` — object names, schemas, row counts, file sizes and SHA-256 checksums, plus the source/compressed DuckDB metadata and compression ratio;
- `data/arm_tax_stats.duckdb.zst` — the complete DuckDB file compressed with ZStandard level 19;
- `data/release/arm_tax_stats-parquet.zip` — all 28 Parquet files and the manifest in one download package;
- `data/release/arm_tax_stats-raw.zip` — all original XLSX/HTML/API files and source catalogues for a complete rebuild.

Ready-made snapshots are published in [GitHub Releases](https://github.com/opendataam/arm-tax-stats/releases).

The exporter verifies every Parquet object with an exact two-way `EXCEPT ALL` comparison and decompresses the `.zst` stream to compare its SHA-256 with the original DuckDB. Raw sources, Parquet files and the compressed `.duckdb.zst` are tracked in git and mirrored in GitHub Releases. The uncompressed working DuckDB, temporary build files and release-staging archives are ignored.

Read Parquet directly with DuckDB or other Arrow-compatible tools:

```bash
duckdb -c "SELECT * FROM read_parquet('data/parquet/v_revenue_latest.parquet') LIMIT 10"
```

To restore the working DuckDB from the compressed snapshot:

```bash
make clean        # removes only the uncompressed working database; snapshots are preserved
make decompress   # restores data/arm_tax_stats.duckdb and checks the manifest checksum
```

Decompression refuses to overwrite an existing database. The command-line tool `zstd` is required (`brew install zstd` on macOS or `apt install zstd` on Debian/Ubuntu). `make all` performs this snapshot step after building the database and executing the notebooks.

## Query

```bash
duckdb data/arm_tax_stats.duckdb -readonly -c "
SELECT period_year, period_type, indicator_en, unit_en, value
FROM v_revenue_latest
WHERE table_id = 'revenues' AND indicator_code = '1' AND period_year = 2025
ORDER BY period_type, period_start_month, measure"
```

Inspection events can be analysed by year and type:

```sql
SELECT reference_year, event_type_code, count(*) AS source_rows
FROM v_inspection_event
GROUP BY ALL
ORDER BY reference_year, event_type_code;
```

`source_rows` counts normalized source rows, not the official number of inspections. Older reports have continuation rows and a separate `reported_quantity` field.

## Jupyter notebooks

Executable examples with explanations are available in all three languages:

- [English notebook](docs/en/examples.ipynb)
- [Հայերեն notebook](docs/hy/examples.ipynb)
- [Русская тетрадь](docs/ru/examples.ipynb)

Each notebook contains SQL queries, result tables and seven charts: annual and monthly revenues, revenue structure, refunds, publication revisions, inspection events and legal acts. It also demonstrates trilingual indicator search, quality checks and tracing a value to its original XLSX cell. Outputs are stored in the notebooks, so they can be read directly on GitHub without running anything.

To open a notebook in JupyterLab:

1. Install the environment (including JupyterLab, pandas, matplotlib and the Python kernel):

   ```bash
   make install
   ```

2. Make sure `data/arm_tax_stats.duckdb` exists. Use the current file, run `make build` for a local rebuild, or `make all` for the full collection pipeline.

3. Start JupyterLab in the required language:

   ```bash
   make lab LANG=en   # English (default)
   make lab LANG=ru   # Russian
   make lab LANG=hy   # Armenian
   ```

The server opens the selected notebook and shows the whole repository. Select **Run → Run All Cells** to reproduce every query and chart. Stop the server with `Ctrl+C` in the terminal. After rebuilding the database, restart the notebook kernel before running the cells again.

The same launch without `make`:

```bash
source .venv/bin/activate
jupyter trust docs/en/examples.ipynb
jupyter lab --config scripts/jupyter_lab_config.py docs/en/examples.ipynb
```

To execute all three notebooks without a browser and save their outputs, run:

```bash
make notebook
```

`make all` also runs this step. The execution script checks every cell, stores tables/charts and marks the notebooks as trusted for the current user. `make notebooks-generate` is a maintainer command: it recreates the notebooks from `scripts/generate_notebooks.py` and clears previous outputs; run `make notebook` afterwards. Use it only after intentionally changing the shared templates.

## Repository layout

```
├── Makefile                    reproducible pipeline commands
├── pyproject.toml              Python package and dependencies
├── src/arm_tax_stats/
│   ├── catalog.py              SRC pages and API → versioned manifests
│   ├── fetch.py                downloads, XLSX validation and checksums
│   ├── xlsx.py                 streaming XLSX reader (values and formulas)
│   ├── parsers/
│   │   ├── revenue.py          amount, growth and share tables
│   │   ├── inspection.py       events, continuations, legal norms and appeals
│   │   └── common.py           periods, units, identifiers and Excel dates
│   ├── translations.py         persistent hy/en/ru translation memory
│   ├── build.py                atomic DuckDB rebuild and quality checks
│   └── docs.py                 generated data dictionary and inventories
├── sql/
│   ├── schema.sql              tables and catalog comments
│   ├── views.sql               trilingual and latest-edition views
│   └── qc.sql                  quality checks
├── scripts/
│   ├── generate_notebooks.py   shared trilingual notebook templates
│   ├── run_notebook.py         execute notebooks and save outputs
│   └── jupyter_lab_config.py   repository-local JupyterLab settings
├── data/
│   ├── catalog/                source manifests (suitable for git)
│   ├── translations/           translation memory and terminology overrides
│   ├── raw/                    collected source snapshot (tracked in git)
│   ├── arm_tax_stats.duckdb    working database (local, ignored by git)
│   ├── arm_tax_stats.duckdb.zst ZStandard snapshot (tracked in git)
│   └── parquet/                per-object Parquet files + manifest (tracked in git)
└── docs/
    ├── en/, hy/, ru/           localized documentation, inventories and examples.ipynb
    └── data_dictionary.md      generated table and column reference
```

## Main tables and views

| object | contents |
|---|---|
| `v_revenue_observation` | every published amount, growth rate and share with trilingual labels and source-cell lineage |
| `v_revenue_latest` | one latest value per logical series and period, removing repeated monthly editions |
| `v_inspection_event` | inspection/study rows, taxpayer identifiers, dates and translated categorical fields |
| `v_inspection_legal_norm` | individual legal norms joined to the trilingual legal-act codebook from the same file |
| `meta_file`, `meta_sheet` | complete provenance and parsing status for every file and sheet |
| `raw_xlsx_cell` | lossless source cells, including formula definitions, shared-formula relationships and XLSX coordinates |
| `source_note` | trilingual titles, headers, explanatory notes and chart captions |
| `translation` | translation memory, method and review flag |
| `qc_summary` | quality checks produced on every build |

See [database.md](docs/en/database.md) and the [data dictionary](docs/data_dictionary.md) for details.

## Important caveats

- Values retain their published units: million AMD, thousand AMD, percent or fraction. No implicit scaling is applied.
- `growth_pct` preserves the source convention. Older tables often use an index around 100, while newer forms may use percentage change; do not compare them without checking the source form.
- Monthly files repeat earlier periods and may revise them. Use `v_revenue_latest` for a deduplicated time series and `v_revenue_observation` to study revisions.
- In older inspection reports, taxpayer attributes are filled down onto continuation rows; `reported_quantity` is not filled down. Original cells remain available in `raw_xlsx_cell`.
- Official taxpayer names and other proper nouns are deliberately not machine-translated. Indicators, categories, legal acts, headings and explanatory notes are translated.
- 2026 is incomplete: the current snapshot includes publications through October 2026.

## Documentation

- [Jupyter notebook with SQL and visualization](docs/en/examples.ipynb)
- [Sources](docs/en/sources.md) · [Files](docs/en/files.md) · [Database](docs/en/database.md)
- [Data quality](docs/en/data_quality.md) · [Maintenance](docs/en/maintenance.md) · [Inventory](docs/en/inventory.md)
- Armenian documentation: [docs/hy](docs/hy/)
- Russian documentation: [docs/ru](docs/ru/)

Data source: State Revenue Committee of the Republic of Armenia, <https://src.am>. No licence for the repository code has been selected; source-data rights remain with the original publisher.
