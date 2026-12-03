import json
import logging
import re
from urllib.parse import urljoin

from lxml import html

from . import config
from .http import Client
from .utils import clean_text, read_json, sha256_bytes, utc_now, write_json

log = logging.getLogger(__name__)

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
MONTHS_FILE = {
    "jan": 1, "hun": 1,
    "feb": 2, "pet": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7, "hul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def page_url(lang: str) -> str:
    return f"{config.BASE_URL}/{config.LANGS[lang]}/taxStatisticsPage?id={config.SECTION_ID}"


def api_url(lang: str) -> str:
    return f"{config.BASE_URL}/{config.LANGS[lang]}/getTaxContent"


def extract_types(page_text: str) -> list[dict]:
    match = re.search(r"window\.types\s*=\s*(\[.*?\]);</script>", page_text, re.DOTALL)
    if not match:
        raise ValueError("window.types was not found on the statistics page")
    return json.loads(match.group(1))


def infer_period(title: str | None, filename: str | None) -> tuple[int | None, int | None]:
    title = title or ""
    filename = filename or ""
    year_match = re.search(r"(?:19|20)\d{2}", title)
    year = int(year_match.group()) if year_match else None
    month = next((number for name, number in MONTHS_HY.items() if name in title), None)
    if month is None:
        stem = filename.rsplit(".", 1)[0].lower()
        month = next((number for name, number in MONTHS_FILE.items() if re.search(rf"(?:^|_){name}(?:$|_|\d)", stem)), None)
    return year, month


def infer_family(title: str | None, filename: str | None) -> str:
    marker = f"{title or ''} {filename or ''}".lower()
    if "ստուգում" in marker or "pekekamut" in marker or "stug" in marker:
        return "inspections"
    return "revenues"


def crawl(client: Client | None = None) -> dict:
    client = client or Client()
    fetched_at = utc_now()
    pages = []
    types: dict[int, dict] = {}
    payloads: dict[tuple[str, int], dict] = {}

    for lang in config.LANGS:
        url = page_url(lang)
        response = client.get(url)
        raw = response.content
        path = config.PAGES_DIR / f"{lang}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        text = raw.decode("utf-8", errors="replace")
        tree = html.fromstring(text)
        title = clean_text(" ".join(tree.xpath("//title/text()")))
        pages.append({"lang": lang, "section_id": config.SECTION_ID, "url": url, "title": title,
                      "fetched_at": fetched_at, "sha256": sha256_bytes(raw)})
        for record in extract_types(text):
            types.setdefault(record["id"], record)
        for type_id in config.TYPE_IDS:
            response = client.get(api_url(lang), params={"typeId": type_id})
            raw = response.content
            payload = response.json()
            if set(payload) != {"content", "archiveContent"}:
                raise ValueError(f"Unexpected API response for {lang}, type {type_id}: {list(payload)}")
            path = config.API_DIR / f"{lang}_type_{type_id}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            payloads[lang, type_id] = payload

    groups: dict[int, dict] = {}
    documents: dict[int, dict] = {}
    files: dict[str, dict] = {}
    for (lang, type_id), payload in payloads.items():
        for group in payload["content"] + payload["archiveContent"]:
            record = groups.setdefault(group["id"], {
                "group_id": group["id"], "type_id": type_id, "publication_year": group["date"],
                "is_archive": bool(int(group["is_archive"])), "created_at": group["created_at"],
                "updated_at": group["updated_at"],
            })
            if record["type_id"] != type_id:
                raise ValueError(f"Group {group['id']} changed type")
            for item in group["content"]:
                document = documents.setdefault(item["id"], {
                    "document_id": item["id"], "group_id": group["id"], "type_id": type_id,
                    "created_at": item["created_at"], "updated_at": item["updated_at"],
                })
                for target_lang, site_lang in config.LANGS.items():
                    for field in ("title", "desc", "file_name", "file_path"):
                        value = item.get(f"{field}_{site_lang}")
                        if value is not None:
                            document[f"{field}_{target_lang}"] = value

    for document_id, document in sorted(documents.items()):
        group = groups[document["group_id"]]
        title_hy = document.get("title_hy")
        for lang in config.LANGS:
            path = document.get(f"file_path_{lang}")
            if not path:
                continue
            filename = document.get(f"file_name_{lang}") or path.rsplit("/", 1)[-1]
            extension = filename.rsplit(".", 1)[-1].lower()
            file_id = f"{document_id}_{lang}"
            year, month = infer_period(title_hy, document.get("file_name_hy") or filename)
            files[file_id] = {
                "file_id": file_id, "document_id": document_id, "group_id": document["group_id"],
                "type_id": document["type_id"], "source_lang": lang, "url": urljoin(config.BASE_URL, path),
                "source_path": path, "original_filename": filename, "ext": extension,
                "family": infer_family(title_hy, filename), "publication_year": group["publication_year"],
                "reference_year": year, "reference_month": month, "is_current": not group["is_archive"],
                "title_hy": title_hy, "title_ru": document.get("title_ru"), "title_en": document.get("title_en"),
                "local_path": f"data/raw/files/{file_id}.{extension}",
            }

    old_files = {record["file_id"]: record for record in read_json(config.CATALOG_DIR / "files.json", [])}
    for file_id, record in files.items():
        old = old_files.get(file_id, {})
        if old.get("url") == record["url"]:
            for key in ("size_bytes", "sha256", "downloaded_at"):
                if key in old:
                    record[key] = old[key]

    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "types.json", [types[key] for key in sorted(types)])
    write_json(config.CATALOG_DIR / "groups.json", [groups[key] for key in sorted(groups)])
    write_json(config.CATALOG_DIR / "documents.json", [documents[key] for key in sorted(documents)])
    write_json(config.CATALOG_DIR / "files.json", [files[key] for key in sorted(files)])
    log.info("Catalogued %d pages, %d groups, %d documents and %d files", len(pages), len(groups), len(documents), len(files))
    return {"pages": pages, "groups": list(groups.values()), "documents": list(documents.values()), "files": list(files.values())}
