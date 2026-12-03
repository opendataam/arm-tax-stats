import logging

import duckdb

from . import config

log = logging.getLogger(__name__)
PREFIXES = [("meta_", "Metadata and provenance"), ("dim_", "Dimensions"), ("raw_", "Lossless source cells"),
            ("revenue_", "Revenue observations"), ("inspection_", "Inspection data"), ("source_", "Source notes"),
            ("translation", "Translations"), ("qc_", "Data quality"), ("v_", "Views")]
TEXT = {
    "en": {"title": "Source inventory", "generated": "Generated from the built DuckDB database by `make docs`; do not edit manually.",
           "summary": "The catalogue contains **{files} files** ({size:.1f} MiB): **{revenues}** revenue publications and **{inspections}** annual inspection reports.",
           "headers": ["file", "family", "publication", "reference period", "sheets", "cells", "size, KiB", "title"],
           "revenues": "revenues", "inspections": "inspections"},
    "hy": {"title": "Աղբյուրների ցանկ", "generated": "Ստեղծված է DuckDB բազայից `make docs` հրամանով․ ձեռքով մի խմբագրեք։",
           "summary": "Կատալոգը ներառում է **{files} ֆայլ** ({size:.1f} ՄԲ)՝ **{revenues}** եկամուտների հրապարակում և **{inspections}** ստուգումների տարեկան հաշվետվություն։",
           "headers": ["ֆայլ", "տեսակ", "հրապարակում", "հաշվետու ժամանակաշրջան", "թերթեր", "բջիջներ", "չափ, ԿԲ", "անվանում"],
           "revenues": "եկամուտներ", "inspections": "ստուգումներ"},
    "ru": {"title": "Перечень источников", "generated": "Создано из итоговой базы DuckDB командой `make docs`; не редактировать вручную.",
           "summary": "Каталог содержит **{files} файлов** ({size:.1f} МиБ): **{revenues}** публикаций о доходах и **{inspections}** годовых отчётов о проверках.",
           "headers": ["файл", "тип", "публикация", "отчётный период", "листов", "ячеек", "размер, КиБ", "название"],
           "revenues": "доходы", "inspections": "проверки"},
}


def md(value) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def row(values) -> str:
    return "| " + " | ".join(md(value) for value in values) + " |"


def write_inventory(connection) -> None:
    files = connection.execute("""
        SELECT file_id, family, publication_year, reference_year, reference_month, n_sheets, n_cells,
               round(size_bytes / 1024.0), title_hy, title_en, title_ru, url
        FROM v_sources ORDER BY reference_year, reference_month NULLS LAST, file_id
    """).fetchall()
    n_revenues = sum(record[1] == "revenues" for record in files)
    n_inspections = len(files) - n_revenues
    size = sum(record[7] or 0 for record in files) / 1024
    for lang, text in TEXT.items():
        lines = [f"# {text['title']}", "", text["generated"], "",
                 text["summary"].format(files=len(files), size=size, revenues=n_revenues, inspections=n_inspections), "",
                 row(text["headers"]), "|" + "---|" * len(text["headers"])]
        for file_id, family, pub_year, ref_year, ref_month, sheets, cells, kb, hy, en, ru, url in files:
            title = {"hy": hy, "en": en, "ru": ru}[lang]
            period = f"{ref_year}-{ref_month:02d}" if ref_month else str(ref_year)
            lines.append(row([f"[{file_id}]({url})", text[family], pub_year, period, sheets, cells, kb, title]))
        path = config.DOCS_DIR / lang / "inventory.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_dictionary(connection) -> None:
    objects = connection.execute("""
        SELECT table_name, 'table', comment FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL
        SELECT view_name, 'view', comment FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1
    """).fetchall()
    columns = connection.execute("""
        SELECT table_name, column_name, data_type, comment
        FROM duckdb_columns() WHERE schema_name = 'main' ORDER BY table_name, column_index
    """).fetchall()
    by_table = {}
    for table, name, data_type, comment in columns:
        by_table.setdefault(table, []).append((name, data_type, comment))
    lines = ["# Data dictionary", "",
             "Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized schema overviews are in [Armenian](hy/database.md) and [Russian](ru/database.md).", ""]
    for prefix, title in PREFIXES:
        selected = [record for record in objects if record[0].startswith(prefix)]
        if not selected:
            continue
        lines.extend([f"## {title}", ""])
        for name, kind, comment in selected:
            count = connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            lines.extend([f"### `{name}` ({kind}, {count:,} rows)", "", md(comment) or "No description.", "",
                          "| column | type | description |", "|---|---|---|"])
            for column, data_type, column_comment in by_table.get(name, []):
                lines.append(row([f"`{column}`", data_type, column_comment]))
            lines.append("")
    path = config.DOCS_DIR / "data_dictionary.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    write_inventory(connection)
    write_dictionary(connection)
    connection.close()
    log.info("Generated the data dictionary and inventories in three languages")
