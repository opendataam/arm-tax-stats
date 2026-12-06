import re

from ..utils import clean_text
from .common import (
    TABLE_NAMES,
    code_text,
    make_indicator,
    parse_period_label,
    raw_value,
    running_period,
    unit_code,
    valid_indicator_code,
)


def has_armenian(value) -> bool:
    return isinstance(value, str) and bool(re.search(r"[\u0531-\u0587]", value))


def significant_note(value) -> bool:
    return has_armenian(value) and len(re.findall(r"[\u0531-\u0587]", value)) >= 5


def base_result(sheet_type: str, target_table: str) -> dict:
    return {"sheet_type": sheet_type, "target_table": target_table, "parse_status": "parsed", "observations": [],
            "aliases": [], "notes": [], "tables": [], "indicators": [], "units": [], "events": [], "legal_acts": [],
            "legal_norms": [], "appeals": [], "unmapped_numeric": []}


def table_record(table_id: str) -> dict:
    return {"table_id": table_id, "name_hy": TABLE_NAMES[table_id]}


def unit_record(code: str) -> dict:
    from .common import UNIT_NAMES
    name, kind = UNIT_NAMES[code]
    return {"unit_code": code, "name_hy": name, "value_kind": kind}


def notes_outside_data(rows, data_rows: set[int], header_row: int, header_end: int) -> list[dict]:
    notes = []
    for row_num, row in rows.items():
        if row_num in data_rows:
            continue
        note_type = "title" if row_num < header_row else ("header" if row_num <= header_end else "footnote")
        for col_num, value in row.items():
            if significant_note(value) and clean_text(value):
                notes.append({"row_num": row_num, "col_num": col_num, "note_type": note_type, "note_hy": clean_text(value)})
    return notes


def observation(file, sheet, row_num, col_num, table_id, indicator, period, measure, unit, value, header) -> dict:
    return {"file_id": file["file_id"], "sheet_index": sheet["index"], "row_num": row_num, "col_num": col_num,
            "table_id": table_id, "indicator_id": indicator["indicator_id"], **period, "measure": measure,
            "unit_code": unit, "value": float(value), "source_header_hy": clean_text(header)}


def find_indicator_header(rows) -> int | None:
    for row_num, row in rows.items():
        if clean_text(row.get(1)) == "Հ/Հ" and (clean_text(row.get(2)) or "").startswith("Ցուցանիշ"):
            return row_num
    return None


def main_table_id(sheet_name: str) -> str:
    compact = re.sub(r"\s+", "", sheet_name).lower()
    if compact.startswith(("ձևn2", "ձև2", "էջ1.1")):
        return "refunds"
    return "revenues"


def parse_indicator_table(rows, file, sheet, header_row: int) -> dict:
    result = base_result("indicator_table", "revenue_observation")
    table_id = main_table_id(sheet["name"])
    result["tables"].append(table_record(table_id))
    header = rows[header_row]
    period_header = rows.get(header_row + 1, {})
    unit_col = 3 if clean_text(header.get(3)) == "Չափման միավոր" else None
    first_value_col = 4 if unit_col else 3
    year = file["reference_year"]
    if year is None:
        raise ValueError(f"Missing reference year for {file['file_id']}")

    sheet_unit = None
    if unit_col is None:
        for row_num, row in rows.items():
            if row_num >= header_row:
                continue
            for value in row.values():
                candidate = unit_code(value)
                if candidate in ("million_amd", "thousand_amd", "amd"):
                    sheet_unit = candidate
        if sheet_unit is None:
            raise ValueError(f"No sheet unit found for {file['file_id']} / {sheet['name']}")

    columns = {}
    previous_header = f"{clean_text(header.get(first_value_col)) or ''} / {clean_text(period_header.get(first_value_col)) or ''}"
    columns[first_value_col] = ({"period_year": year - 1, "period_start_month": 1, "period_end_month": 12,
                                 "period_type": "year"}, "amount", previous_header)
    last_period = None
    max_data_col = max((col for row_num, row in rows.items() if row_num > header_row + 2 for col, value in row.items()
                        if isinstance(value, (int, float)) and not isinstance(value, bool)), default=first_value_col)
    for col in range(first_value_col + 1, max(max_data_col, max(period_header, default=0)) + 1):
        text = period_header.get(col)
        if "աճի տեմպ" in (clean_text(text) or "").casefold():
            if last_period is None:
                raise ValueError(f"Growth column without a period at {file['file_id']} / {sheet['name']} / {col}")
            columns[col] = (last_period, "growth_pct", text)
            continue
        parsed = running_period(text, year, file["reference_month"])
        if parsed:
            last_period, measure = parsed
            columns[col] = (last_period, measure, text)
        elif clean_text(text):
            raise ValueError(f"Unknown period header {text!r} at {file['file_id']} / {sheet['name']} / column {col}")

    data_rows = set()
    parent_labels = {}
    for row_num in sorted(rows):
        if row_num <= header_row + 2:
            continue
        row = rows[row_num]
        if not valid_indicator_code(row.get(1)) or not clean_text(row.get(2)):
            continue
        code = code_text(row.get(1))
        depth = len(code.split("."))
        parent_label = parent_labels.get(depth - 1)
        indicator = make_indicator(table_id, code, row.get(2), parent_label)
        parent_labels[depth] = row.get(2)
        parent_labels = {level: label for level, label in parent_labels.items() if level <= depth}
        result["indicators"].append(indicator)
        result["aliases"].append({"indicator_id": indicator["indicator_id"], "file_id": file["file_id"],
                                  "sheet_index": sheet["index"], "row_num": row_num,
                                  "raw_code": raw_value(row.get(1)), "raw_label": clean_text(row.get(2))})
        data_rows.add(row_num)
        row_unit = unit_code(row.get(unit_col)) if unit_col else sheet_unit
        if row_unit is None:
            raise ValueError(f"Unknown unit {row.get(unit_col)!r} at {file['file_id']} / {sheet['name']} / row {row_num}")
        result["units"].append(unit_record(row_unit))
        for col, value in row.items():
            if col < first_value_col or not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            if col not in columns:
                if value == 0:
                    result["unmapped_numeric"].append({"file_id": file["file_id"], "sheet_index": sheet["index"],
                                                       "row_num": row_num, "col_num": col, "value": 0.0,
                                                       "reason": "zero outside recognized period columns"})
                    continue
                raise ValueError(f"Unparsed numeric value at {file['file_id']} / {sheet['name']} / {row_num}:{col}")
            period, measure, source_header = columns[col]
            current_unit = "percent" if measure == "growth_pct" else row_unit
            if current_unit == "percent":
                result["units"].append(unit_record("percent"))
            result["observations"].append(observation(file, sheet, row_num, col, table_id, indicator, period,
                                                      measure, current_unit, value, source_header))
    if not data_rows:
        raise ValueError(f"No indicator rows found in {file['file_id']} / {sheet['name']}")
    result["notes"] = notes_outside_data(rows, data_rows, header_row, header_row + 2)
    return result


def share_table_id(rows, sheet_name: str, header_row: int) -> str:
    compact = re.sub(r"\s+", "", sheet_name).lower()
    context = " ".join(str(value) for row_num, row in rows.items() if row_num <= header_row for value in row.values())
    if compact.startswith(("ձևn4", "ձև4")) or "փոխհատուց" in context:
        return "refund_structure"
    return "revenue_structure"


def find_share_header(rows):
    for row_num, row in sorted(rows.items()):
        for label_col, value in row.items():
            if clean_text(value) not in ("Ցուցանիշ", "Ցուցանիշը"):
                continue
            periods = {col: parse_period_label(raw) for col, raw in row.items() if col > label_col}
            periods = {col: period for col, period in periods.items() if period}
            if periods:
                code_col = label_col - 1 if clean_text(row.get(label_col - 1)) == "Հ/Հ" else None
                return row_num, label_col, code_col, periods
    return None


def parse_share_table(rows, file, sheet) -> dict:
    found = find_share_header(rows)
    if not found:
        raise ValueError(f"No share header found in {file['file_id']} / {sheet['name']}")
    header_row, label_col, code_col, periods = found
    result = base_result("share_table", "revenue_observation")
    table_id = share_table_id(rows, sheet["name"], header_row)
    result["tables"] = [table_record(table_id)]
    result["units"] = [unit_record("fraction")]
    data_rows = set()
    for row_num in sorted(rows):
        if row_num <= header_row:
            continue
        row = rows[row_num]
        label = clean_text(row.get(label_col))
        if not label or not has_armenian(label):
            continue
        numeric = {col: value for col, value in row.items() if col in periods and isinstance(value, (int, float))
                   and not isinstance(value, bool)}
        if not numeric:
            continue
        code = code_text(row.get(code_col)) if code_col else None
        indicator = make_indicator(table_id, code, label)
        result["indicators"].append(indicator)
        result["aliases"].append({"indicator_id": indicator["indicator_id"], "file_id": file["file_id"],
                                  "sheet_index": sheet["index"], "row_num": row_num,
                                  "raw_code": raw_value(row.get(code_col)) if code_col else None, "raw_label": label})
        data_rows.add(row_num)
        for col, value in numeric.items():
            result["observations"].append(observation(file, sheet, row_num, col, table_id, indicator, periods[col],
                                                      "share_fraction", "fraction", value, rows[header_row].get(col)))
    result["notes"] = notes_outside_data(rows, data_rows, header_row, header_row)
    return result


def parse_revenue_sheet(rows, file, sheet) -> dict:
    header_row = find_indicator_header(rows)
    if header_row is not None:
        return parse_indicator_table(rows, file, sheet, header_row)
    return parse_share_table(rows, file, sheet)
