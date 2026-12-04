from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
API_DIR = RAW_DIR / "api"
FILES_DIR = RAW_DIR / "files"
CATALOG_DIR = DATA_DIR / "catalog"
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"
DUCKDB_PATH = DATA_DIR / "arm_tax_stats.duckdb"
ZSTD_PATH = DATA_DIR / "arm_tax_stats.duckdb.zst"
PARQUET_DIR = DATA_DIR / "parquet"
RELEASE_DIR = DATA_DIR / "release"
PARQUET_ZIP_PATH = RELEASE_DIR / "arm_tax_stats-parquet.zip"
RAW_ZIP_PATH = RELEASE_DIR / "arm_tax_stats-raw.zip"

BASE_URL = "https://src.am"
SECTION_ID = 127
LANGS = {"hy": "am", "ru": "ru", "en": "en"}
TYPE_IDS = (1, 2)

USER_AGENT = "arm-tax-stats-collector/0.1 (open data research; python-requests)"
HTTP_TIMEOUT = 120
HTTP_RETRIES = 4
HTTP_DELAY = 0.25
