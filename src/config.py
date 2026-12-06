"""Central config. Reads from .env where present; otherwise uses safe defaults.

Why: keeps credentials out of source code and lets pytest run against SQLite
without a live MySQL server.
"""
from __future__ import annotations
import os
from pathlib import Path
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass  # dotenv is optional

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR       = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORTS_DIR   = ROOT / "reports"
EXCEL_DIR     = ROOT / "excel"


@dataclass(frozen=True)
class DBConfig:
    driver: str   # "mysql" or "sqlite"
    host: str
    port: int
    user: str
    password: str
    database: str
    sqlite_path: str


def get_db_config() -> DBConfig:
    """Pick MySQL when env vars are present; otherwise SQLite for local/dev/tests."""
    driver = os.getenv("CREDITLENS_DB_DRIVER", "sqlite").lower()
    return DBConfig(
        driver      = driver,
        host        = os.getenv("CREDITLENS_DB_HOST",     "127.0.0.1"),
        port        = int(os.getenv("CREDITLENS_DB_PORT", "3306")),
        user        = os.getenv("CREDITLENS_DB_USER",     "root"),
        password    = os.getenv("CREDITLENS_DB_PASSWORD", ""),
        database    = os.getenv("CREDITLENS_DB_NAME",     "msme_creditlens"),
        sqlite_path = os.getenv("CREDITLENS_SQLITE_PATH", str(ROOT / "msme_creditlens.sqlite3")),
    )
