import logging
from collections import defaultdict
from itertools import islice

import duckdb

from . import config
from .parsers.inspection import parse_inspection_sheet
from .parsers.revenue import parse_revenue_sheet
from .translations import translated, translation_map
from .utils import clean_text, read_json, sha256_file
from .xlsx import Workbook

log = logging.getLogger(__name__)


def insert(connection, table: str, records, batch_size: int = 5000) -> int:
    columns = [row[0] for row in connection.execute(f"DESCRIBE {table}").fetchall()]
    iterator = iter(records)
    total = 0
    while True:
        batch = list(islice(iterator, batch_size))
        if not batch:
            break
        values = [record.get(column) for record in batch for column in columns]
        row_placeholders = "(" + ", ".join("?" for _ in columns) + ")"
        placeholders = ", ".join(row_placeholders for _ in batch)
        connection.execute(f"INSERT INTO {table} VALUES {placeholders}", values)
        total += len(batch)
    return total


def boolean(value) -> bool:
    return value is True or str(value).casefold() in ("1", "true", "yes")


def load_metadata(connection, translations) -> list[dict]:
    insert(connection, "meta_language", [
        {"lang": "hy", "site_code": "am", "name_en": "Armenian", "name_native": "Հայերեն"},
        {"lang": "en", "site_code": "en", "name_en": "English", "name_native": "English"},
        {"lang": "ru", "site_code": "ru", "name_en": "Russian", "name_native": "Русский"},
    ])
    insert(connection, "meta_page", read_json(config.CATALOG_DIR / "pages.json", []))
    types = read_json(config.CATALOG_DIR / "types.json", [])
    insert(connection, "meta_type", [{"type_id": record["id"], "sequence": record.get("sequence"),
                                      "title_hy": record.get("title_am"), "title_en": record.get("title_en"),
                                      "title_ru": record.get("title_ru")} for record in types])
    insert(connection, "meta_group", read_json(config.CATALOG_DIR / "groups.json", []))
    documents = read_json(config.CATALOG_DIR / "documents.json", [])
    for record in documents:
        for lang in ("en", "ru"):
            if not record.get(f"title_{lang}"):
                record[f"title_{lang}"] = translated(translations, record.get("title_hy"), lang)
    insert(connection, "meta_document", documents)
    files = read_json(config.CATALOG_DIR / "files.json", [])
    insert(connection, "meta_file", files)
    return sorted(files, key=lambda record: (record.get("reference_year") or 0, record.get("reference_month") or 0,
                                             record["file_id"]))


def raw_record(file_id: str, sheet_index: int, cell) -> dict:
    is_number = isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool)
    return {"file_id": file_id, "sheet_index": sheet_index, "row_num": cell.row, "col_num": cell.col,
            "cell_ref": cell.ref, "cell_type": cell.cell_type,
            "value_text": cell.value if isinstance(cell.value, str) else None,
            "value_number": float(cell.value) if is_number else None,
            "value_bool": cell.value if isinstance(cell.value, bool) else None,
            "formula": cell.formula, "formula_type": cell.formula_type, "formula_ref": cell.formula_ref,
            "formula_shared_index": cell.formula_shared_index}


def process_file(connection, file: dict, translations, dimensions) -> None:
    path = config.ROOT / file["local_path"]
    if not path.exists():
        raise FileNotFoundError(path)
    if file.get("size_bytes") and path.stat().st_size != file["size_bytes"]:
        raise ValueError(f"Size changed for {path}")
    if file.get("sha256") and sha256_file(path) != file["sha256"]:
        raise ValueError(f"SHA-256 changed for {path}")
    with Workbook(path) as workbook:
        for sheet in workbook.sheets:
            rows = defaultdict(dict)
            raw_batch = []
            n_cells = 0
            numeric_cells = 0
            for cell in workbook.iter_cells(sheet):
                n_cells += 1
                raw_batch.append(raw_record(file["file_id"], sheet["index"], cell))
                if len(raw_batch) >= 10000:
                    insert(connection, "raw_xlsx_cell", raw_batch)
                    raw_batch.clear()
                if cell.value is not None:
                    rows[cell.row][cell.col] = cell.value
                    if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
                        numeric_cells += 1
            if raw_batch:
                insert(connection, "raw_xlsx_cell", raw_batch)
            if file["family"] == "revenues":
                result = parse_revenue_sheet(rows, file, sheet)
            else:
                result = parse_inspection_sheet(rows, file, sheet)
            for record in result["tables"]:
                dimensions["tables"][record["table_id"]] = record
            for record in result["units"]:
                dimensions["units"][record["unit_code"]] = record
            for record in result["indicators"]:
                dimensions["indicators"][record["indicator_id"]] = record
            for record in result["legal_acts"]:
                dimensions["legal_acts"][(record["file_id"], record["act_code"])] = record
            insert(connection, "dim_indicator_alias", result["aliases"])
            insert(connection, "revenue_observation", result["observations"])
            notes = []
            for record in result["notes"]:
                notes.append({**record, "file_id": file["file_id"], "sheet_index": sheet["index"],
                              "note_en": translated(translations, record["note_hy"], "en"),
                              "note_ru": translated(translations, record["note_hy"], "ru")})
            insert(connection, "source_note", notes)
            events = []
            for record in result["events"]:
                events.append({**record, "legal_form_en": translated(translations, record.get("legal_form_hy"), "en"),
                               "legal_form_ru": translated(translations, record.get("legal_form_hy"), "ru")})
            insert(connection, "inspection_event", events)
            insert(connection, "inspection_legal_norm", result["legal_norms"])
            insert(connection, "inspection_appeal", result["appeals"])
            insert(connection, "qc_unmapped_numeric_cell", result["unmapped_numeric"])
            parsed_rows = (len(result["observations"]) + len(result["events"]) + len(result["legal_acts"]))
            title_hy = clean_text(sheet["name"])
            insert(connection, "meta_sheet", [{
                "file_id": file["file_id"], "sheet_index": sheet["index"], "sheet_name": sheet["name"],
                "sheet_state": sheet["state"], "sheet_type": result["sheet_type"], "title_hy": title_hy,
                "title_en": translated(translations, title_hy, "en"), "title_ru": translated(translations, title_hy, "ru"),
                "source_rows": len(rows), "n_cells": n_cells, "numeric_cells": numeric_cells,
                "parsed_rows": parsed_rows, "target_table": result["target_table"], "parse_status": result["parse_status"],
            }])


def insert_dimensions(connection, dimensions, translations) -> None:
    records = []
    for record in dimensions["tables"].values():
        records.append({**record, "name_en": translated(translations, record["name_hy"], "en"),
                        "name_ru": translated(translations, record["name_hy"], "ru")})
    insert(connection, "dim_table", records)
    records = []
    for record in dimensions["indicators"].values():
        records.append({**record, "label_en": translated(translations, record["label_hy"], "en"),
                        "label_ru": translated(translations, record["label_hy"], "ru")})
    insert(connection, "dim_indicator", records)
    records = []
    for record in dimensions["units"].values():
        records.append({**record, "name_en": translated(translations, record["name_hy"], "en"),
                        "name_ru": translated(translations, record["name_hy"], "ru")})
    insert(connection, "dim_unit", records)
    records = []
    for record in dimensions["legal_acts"].values():
        records.append({**record, "name_en": translated(translations, record["name_hy"], "en"),
                        "name_ru": translated(translations, record["name_hy"], "ru")})
    insert(connection, "dim_legal_act", records)


def build() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = config.DATA_DIR / "arm_tax_stats.building.duckdb"
    temporary.unlink(missing_ok=True)
    connection = duckdb.connect(str(temporary))
    translations = translation_map()
    dimensions = {"tables": {}, "units": {}, "indicators": {}, "legal_acts": {}}
    try:
        connection.execute("PRAGMA disable_progress_bar")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        files = load_metadata(connection, translations)
        if not files:
            raise RuntimeError("The source catalogue is empty")
        for index, file in enumerate(files, 1):
            process_file(connection, file, translations, dimensions)
            log.info("[%d/%d] parsed %s", index, len(files), file["file_id"])
        insert_dimensions(connection, dimensions, translations)
        insert(connection, "translation", [{"text_id": record["text_id"], "hy": source_text,
                                            "en": record.get("en") or None, "ru": record.get("ru") or None,
                                            "method": record.get("method") or None,
                                            "reviewed": boolean(record.get("reviewed"))}
                                           for source_text, record in sorted(translations.items())])
        connection.execute((config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        connection.execute((config.SQL_DIR / "qc.sql").read_text(encoding="utf-8"))
        counts = dict(connection.execute("SELECT check_name, details FROM qc_summary").fetchall())
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall()
        connection.close()
        if errors:
            raise RuntimeError(f"Database quality checks failed: {errors}")
        temporary.replace(config.DUCKDB_PATH)
        log.info("Built %s: %s observations, %s inspection events, %s raw cells", config.DUCKDB_PATH,
                 counts.get("revenue_observations"), counts.get("inspection_events"), counts.get("raw_cells"))
    except Exception:
        connection.close()
        temporary.unlink(missing_ok=True)
        raise


def print_qc() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    rows = connection.execute("SELECT check_name, status, details FROM qc_summary ORDER BY check_name").fetchall()
    connection.close()
    for name, status, details in rows:
        print(f"{status:5} {name:28} {details}")
    if any(status == "ERROR" for _, status, _ in rows):
        raise RuntimeError("Database has failed quality checks")
