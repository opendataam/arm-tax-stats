import hashlib
import re
from datetime import datetime, timedelta

from ..utils import clean_text

MONTHS_HY = {
    "հունվար": 1,
    "փետրվար": 2,
    "մարտ": 3,
    "ապրիլ": 4,
    "մայիս": 5,
    "հունիս": 6,
    "հուլիս": 7,
    "օգոստոս": 8,
    "սեպտեմբեր": 9,
    "հոկտեմբեր": 10,
    "նոյեմբեր": 11,
    "դեկտեմբեր": 12,
}
TABLE_NAMES = {
    "revenues": "ՀՀ ՊԵԿ կողմից վերահսկվող եկամուտներ",
    "refunds": "ՀՀ բյուջեից փոխհատուցման (վերադարձման) ենթակա գումարներ",
    "revenue_structure": "Հարկային եկամուտների կառուցվածք",
    "refund_structure": "Փոխհատուցվող գումարների կառուցվածք",
}
UNIT_NAMES = {
    "million_amd": ("մլն դրամ", "amount"),
    "thousand_amd": ("հազ․ դրամ", "amount"),
    "amd": ("դրամ", "amount"),
    "percent": ("%", "percentage"),
    "fraction": ("տեսակարար կշիռ", "fraction"),
    "count": ("քանակ", "count"),
}


def stable_id(*parts) -> str:
    return hashlib.sha256("\x1f".join(str(part) for part in parts).encode("utf-8")).hexdigest()[:24]


def code_text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = clean_text(value)
    if not text:
        return None
    text = re.sub(r"\s+", "", text).rstrip(".")
    return text or None


def valid_indicator_code(value) -> bool:
    code = code_text(value)
    return bool(code and re.fullmatch(r"\d+(?:\.\d+)*", code))


def canonical_label(value) -> str:
    text = clean_text(value) or ""
    text = re.sub(r"(?<=[\u0531-\u0587A-Za-z\)])\s*(?:[0-9]+|[¹²³⁴⁵⁶]+)\s*\*?$", "", text).strip()
    return text


def label_key(value) -> str:
    text = canonical_label(value).casefold()
    return re.sub(r"[\s\-‑–—`’'\"«»„“(),.:;]+", "", text)


def make_indicator(table_id: str, code, label, parent_label=None) -> dict:
    code = code_text(code)
    label_hy = canonical_label(label)
    series_id = stable_id(table_id, label_key(label_hy)) if parent_label is None else stable_id(
        table_id, label_key(parent_label), label_key(label_hy)
    )
    return {
        "indicator_id": stable_id(table_id, code or "", label_key(label_hy)),
        "series_id": series_id,
        "table_id": table_id,
        "indicator_code": code,
        "label_hy": label_hy,
    }


def unit_code(value) -> str | None:
    text = (clean_text(value) or "").casefold()
    compact = re.sub(r"[\s.․]+", "", text)
    if "մլն" in compact and "դրամ" in compact:
        return "million_amd"
    if "հազ" in compact and "դրամ" in compact:
        return "thousand_amd"
    if compact == "դրամ":
        return "amd"
    if "%" in compact or "տոկոս" in compact:
        return "percent"
    if compact == "քանակ":
        return "count"
    return None


def month_in_text(value) -> int | None:
    text = (clean_text(value) or "").casefold()
    return next((month for name, month in MONTHS_HY.items() if name in text), None)


def parse_period_label(value) -> dict | None:
    text = clean_text(value)
    if not text:
        return None
    year_match = re.search(r"(?:19|20)\d{2}", text)
    if not year_match:
        return None
    year = int(year_match.group())
    quarter = re.search(r"([1-4])\s*-\s*(?:ին|րդ)\s*եռամսյակ", text, re.IGNORECASE)
    if quarter:
        number = int(quarter.group(1))
        return {"period_year": year, "period_start_month": (number - 1) * 3 + 1,
                "period_end_month": number * 3, "period_type": "quarter"}
    month = month_in_text(text)
    if month:
        return {"period_year": year, "period_start_month": month, "period_end_month": month, "period_type": "month"}
    return None


def running_period(value, year: int, report_month: int | None) -> tuple[dict, str] | None:
    text = clean_text(value)
    if not text or year is None:
        return None
    folded = text.casefold()
    if "աճի տեմպ" in folded:
        return None
    if "տարվա սկզբից" in folded and report_month:
        return {"period_year": year, "period_start_month": 1, "period_end_month": report_month, "period_type": "ytd"}, "amount"
    names = [(name, month) for name, month in MONTHS_HY.items() if name in folded]
    if not names:
        return None
    normalized = re.sub(r"[\s‑–—]+", "", folded).replace("–", "-").replace("—", "-")
    if "-" in normalized:
        end_month = max(month for _, month in names)
        return {"period_year": year, "period_start_month": 1, "period_end_month": end_month, "period_type": "ytd"}, "amount"
    month = names[0][1]
    return {"period_year": year, "period_start_month": month, "period_end_month": month, "period_type": "month"}, "amount"


def excel_date(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if 1 <= value <= 100000:
            return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
        return None
    text = clean_text(value)
    if not text or text == "-":
        return None
    text = re.sub(r"/+", "/", text)
    for pattern in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    return None


def raw_value(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return clean_text(value)
