import re

from ..utils import clean_text
from .common import code_text, excel_date, raw_value
from .revenue import has_armenian, significant_note

EVENT_TYPES = {
    "ստուգում": "inspection",
    "վերստուգում": "reinspection",
    "ուսումնասիրություն": "study",
}
APPEAL_CODES = {"Հ": "tax", "Տ": "inspection", "Դ": "court"}


def empty_result(sheet_type: str, target_table: str | None) -> dict:
    return {"sheet_type": sheet_type, "target_table": target_table, "parse_status": "parsed", "observations": [],
            "aliases": [], "notes": [], "tables": [], "indicators": [], "units": [], "events": [], "legal_acts": [],
            "legal_norms": [], "appeals": [], "unmapped_numeric": []}


def tin_text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value)).zfill(8)
    text = clean_text(value)
    if text and re.fullmatch(r"\d+", text):
        return text.zfill(8)
    return text


def find_main_header(rows) -> int | None:
    for row_num, row in rows.items():
        if any("Հարկ վճարողի լրիվ անվանումը" in (clean_text(value) or "") for value in row.values()):
            return row_num
    return None


def header_notes(rows, header_row: int) -> list[dict]:
    notes = []
    for row_num, row in rows.items():
        if row_num > header_row + 2:
            continue
        for col_num, value in row.items():
            if significant_note(value) and clean_text(value):
                notes.append({"row_num": row_num, "col_num": col_num,
                              "note_type": "title" if row_num < header_row else "header", "note_hy": clean_text(value)})
    return notes


def parse_main_sheet(rows, file, sheet, header_row: int) -> dict:
    result = empty_result("inspection_events", "inspection_event")
    result["notes"] = header_notes(rows, header_row)
    subheader = rows.get(header_row + 1, {})
    start_col = next((col for col, value in subheader.items() if "սկիզբ" in (clean_text(value) or "")), None)
    if start_col is None:
        raise ValueError(f"Inspection start-date column not found in {file['file_id']} / {sheet['name']}")
    end_col = start_col + 1
    basis_col = start_col + 2
    norms_col = start_col + 3
    appeal_col = start_col + 4
    quantity_col = 6 if start_col == 7 else None
    previous = {"taxpayer_name_hy": None, "legal_form_hy": None, "taxpayer_tin": None, "event_type_hy": None}

    for row_num in sorted(rows):
        if row_num <= header_row + 2:
            continue
        row = rows[row_num]
        if not any(value is not None for value in row.values()):
            continue
        serial = code_text(row.get(1))
        original_name = clean_text(row.get(2))
        original_form = clean_text(row.get(3))
        original_tin = tin_text(row.get(4))
        original_type = clean_text(row.get(5))
        start = row.get(start_col)
        if not serial and not original_name and excel_date(start) is None:
            continue
        row_kind = "continuation" if original_name is None and previous["taxpayer_name_hy"] is not None else "primary"
        current = {
            "taxpayer_name_hy": original_name or previous["taxpayer_name_hy"],
            "legal_form_hy": original_form or previous["legal_form_hy"],
            "taxpayer_tin": original_tin or previous["taxpayer_tin"],
            "event_type_hy": original_type or previous["event_type_hy"],
        }
        previous = current
        event_type_code = EVENT_TYPES.get((current["event_type_hy"] or "").casefold())
        quantity = row.get(quantity_col) if quantity_col else None
        if not isinstance(quantity, (int, float)) or isinstance(quantity, bool):
            quantity = None
        event = {"file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num, "serial_no": serial,
                 "row_kind": row_kind, **current, "event_type_code": event_type_code,
                 "reported_quantity": float(quantity) if quantity is not None else None,
                 "start_date": excel_date(start), "end_date": excel_date(row.get(end_col)),
                 "start_raw": raw_value(start), "end_raw": raw_value(row.get(end_col)),
                 "basis_code": raw_value(row.get(basis_col)), "legal_norms_raw": raw_value(row.get(norms_col)),
                 "appeal_raw": raw_value(row.get(appeal_col))}
        result["events"].append(event)
        norms = event["legal_norms_raw"]
        if norms and norms != "-":
            for sequence, norm in enumerate(re.split(r"[,;]", norms), 1):
                norm = clean_text(norm)
                if not norm or norm == "-":
                    continue
                match = re.match(r"^(\d+)(?=\s*(?:-|$|հավելված))", norm) or re.match(r"^հավելված\s*(\d+)(?=\s*(?:-|$))", norm)
                act_code = int(match.group(1)) if match else None
                if act_code == 0:
                    act_code = None
                result["legal_norms"].append({"file_id": file["file_id"], "sheet_index": sheet["index"],
                                              "row_num": row_num, "norm_seq": sequence, "norm_raw": norm,
                                              "act_code": act_code})
        appeal = event["appeal_raw"] or ""
        for marker, code in APPEAL_CODES.items():
            if marker in appeal:
                result["appeals"].append({"file_id": file["file_id"], "sheet_index": sheet["index"],
                                          "row_num": row_num, "appeal_code": code})
    if not result["events"]:
        raise ValueError(f"No inspection rows found in {file['file_id']} / {sheet['name']}")
    return result


def parse_code_sheet(rows, file, sheet) -> dict:
    result = empty_result("legal_act_codes", "dim_legal_act")
    for row_num, row in sorted(rows.items()):
        code = row.get(1)
        name = clean_text(row.get(2))
        if not isinstance(code, (int, float)) or isinstance(code, bool) or not name:
            if has_armenian(name):
                result["notes"].append({"row_num": row_num, "col_num": 2, "note_type": "header", "note_hy": name})
            continue
        result["legal_acts"].append({"file_id": file["file_id"], "act_code": int(code), "name_hy": name})
    if not result["legal_acts"]:
        raise ValueError(f"No legal act codes found in {file['file_id']} / {sheet['name']}")
    return result


def parse_inspection_sheet(rows, file, sheet) -> dict:
    header_row = find_main_header(rows)
    if header_row is not None:
        return parse_main_sheet(rows, file, sheet, header_row)
    return parse_code_sheet(rows, file, sheet)
