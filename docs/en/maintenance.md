# Maintenance

**English** | [Հայերեն](../hy/maintenance.md) | [Русский](../ru/maintenance.md)

## Routine update

```bash
make install          # only when the environment/dependencies need updating
make catalog          # refresh pages, API responses and JSON manifests
make fetch            # download new or changed files
make build            # discover new labels and validate all source structures
make translate        # translate only strings missing from the persistent memory
make build            # final trilingual database
make qc
make docs
make notebook
make snapshot
```

`make all` runs the same sequence after installation. The raw snapshot is intentionally outside git; the small manifests and translation CSV files are suitable for version control. A reproducible data release should include `data/raw/`, `data/catalog/`, `data/translations/`, the DuckDB file and a checksum manifest.

## Updating translations

Machine results are cached in `data/translations/labels.csv`; rerunning translation does not call the service for strings already translated. Prefer adding or correcting terminology in `data/translations/overrides.csv`:

```csv
hy,en,ru
"Շահութահարկ","Profit tax","Налог на прибыль"
```

Then run `make build`. Overrides take precedence and are marked `manual_override` with `reviewed = true`. The translation service is not required when all current strings are cached.

If the translation command is interrupted, completed batches are saved every 20 requests; rerun it to resume. `translate --offline` refreshes the manifest without network access but leaves missing translations empty, and QC reports the remaining coverage gap.

## Handling new SRC layouts

The parser deliberately fails on an unknown period heading, missing unit, missing indicator rows or a non-zero numeric value outside recognized period columns. Do not silence these errors globally. Inspect the referenced file/sheet/cell and add the narrowest layout rule in `src/arm_tax_stats/parsers/`.

Zero-only cells outside period headings are retained in `raw_xlsx_cell` and listed in `qc_unmapped_numeric_cell`; they are not silently converted into observations. Any non-zero unmapped value aborts the build.

After a parser change:

1. Run `make lint`.
2. Rebuild the entire database, not only the changed workbook.
3. Check `qc_summary`, especially sheet parsing, periods, event types, dates and translation coverage.
4. Compare a known value with the original XLSX through `v_revenue_observation` or `v_inspection_event`.
5. Regenerate inventories and the data dictionary with `make docs`.

## Catalogue changes and removed files

The catalogue command preserves download metadata only when a file URL is unchanged. A new URL under the same document/file identifier is downloaded and checked again. Files removed by SRC disappear from the current `files.json` build set; their old raw downloads may remain on disk but are not loaded. Keep dated raw snapshots if historical catalogue membership matters.

The empty large-taxpayer subsection is expected in the current source and should not be “fixed” by removing its manifest records. If SRC publishes files there later, the collector will catalogue them, but a new parser family may be required.

## Schema changes

Define tables and catalog comments in `sql/schema.sql`, analytical views in `sql/views.sql`, and checks in `sql/qc.sql`. Keep source-coordinate primary keys and trilingual dimensions. The build always recreates the database, so no migration of the generated DuckDB file is needed; document any exported downstream schema changes separately.

## Notebook outputs

After a data update, run `make notebook` to execute `docs/en/examples.ipynb`, `docs/hy/examples.ipynb` and `docs/ru/examples.ipynb` against the rebuilt database and save their tables and charts. The command stops on the first cell error and signs the completed notebooks for the current user.

The shared source templates are in `scripts/generate_notebooks.py`. `make notebooks-generate` recreates all three notebooks and clears their outputs; use it only after changing the templates, then run `make notebook`. `make lab LANG=en` (or `hy`/`ru`) opens the selected notebook with repository-local JupyterLab settings.
