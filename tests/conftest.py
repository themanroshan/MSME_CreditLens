import os
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Force SQLite for tests
@pytest.fixture(autouse=True)
def _force_sqlite(tmp_path, monkeypatch):
    monkeypatch.setenv("CREDITLENS_DB_DRIVER", "sqlite")
    monkeypatch.setenv("CREDITLENS_SQLITE_PATH", str(tmp_path / "test.sqlite3"))
    yield
