"""Thin DB layer. One factory, two drivers (MySQL / SQLite).

We use SQLAlchemy Core so the ETL code is identical for both. The SQL files
under mysql/ are MySQL-dialect; for the SQLite smoke-test path we create an
equivalent schema inline (same columns, loosened types) so pytest can run
without a live MySQL server.
"""
from __future__ import annotations
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from . import config


def make_engine() -> Engine:
    cfg = config.get_db_config()
    if cfg.driver == "mysql":
        # URL-encode the password so special characters like @ don't break
        # the connection string parser.
        safe_password = quote_plus(cfg.password)
        url = (f"mysql+mysqlconnector://{cfg.user}:{safe_password}"
               f"@{cfg.host}:{cfg.port}/{cfg.database}")
        return create_engine(url, pool_pre_ping=True, future=True)
    # sqlite
    return create_engine(f"sqlite:///{cfg.sqlite_path}", future=True)


SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS dim_state (
    state_code TEXT PRIMARY KEY,
    state_name TEXT UNIQUE NOT NULL,
    state_type TEXT NOT NULL,
    region     TEXT
);
CREATE TABLE IF NOT EXISTS dim_financial_year (
    fy_code       TEXT PRIMARY KEY,
    fy_start_date TEXT NOT NULL,
    fy_end_date   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_scheme (
    scheme_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_code  TEXT UNIQUE NOT NULL,
    scheme_name  TEXT NOT NULL,
    operator     TEXT NOT NULL,
    launched_on  TEXT,
    closed_on    TEXT
);
CREATE TABLE IF NOT EXISTS source_metadata (
    source_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file     TEXT NOT NULL,
    source_url      TEXT NOT NULL,
    retrieved_on    TEXT NOT NULL,
    data_as_of      TEXT,
    reporting_basis TEXT NOT NULL,
    notes           TEXT
);
CREATE TABLE IF NOT EXISTS fact_cgtmse_state_cumulative (
    state_code         TEXT NOT NULL,
    data_as_of         TEXT NOT NULL,
    guarantees_count   INTEGER,
    amount_approved_cr REAL,
    source_id          INTEGER NOT NULL,
    PRIMARY KEY (state_code, data_as_of)
);
CREATE TABLE IF NOT EXISTS fact_cgtmse_india_timeline (
    data_as_of            TEXT PRIMARY KEY,
    fy_code               TEXT,
    cumulative_guarantees INTEGER,
    cumulative_amount_cr  REAL,
    period_amount_cr      REAL,
    source_id             INTEGER NOT NULL,
    notes                 TEXT
);
CREATE TABLE IF NOT EXISTS fact_eclgs_scheme_snapshot (
    scheme_id               INTEGER NOT NULL,
    data_as_of              TEXT    NOT NULL,
    total_guarantees_issued INTEGER,
    total_amount_cr         REAL,
    msme_guarantees_issued  INTEGER,
    msme_amount_cr          REAL,
    source_id               INTEGER NOT NULL,
    notes                   TEXT,
    PRIMARY KEY (scheme_id, data_as_of)
);
"""


def init_schema(engine: Engine) -> None:
    """Create tables. For SQLite we use the inline schema; for MySQL the
    repository ships `mysql/02_create_tables.sql` which should be run in
    Workbench before this ETL. We only init inline when using SQLite."""
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as conn:
        for stmt in SQLITE_SCHEMA.strip().split(";"):
            if stmt.strip():
                conn.execute(text(stmt))


def upsert_source(engine: Engine, source_file: str, source_url: str,
                  retrieved_on: str, data_as_of: str | None,
                  reporting_basis: str, notes: str = "") -> int:
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO source_metadata(source_file, source_url, retrieved_on,
                                        data_as_of, reporting_basis, notes)
            VALUES (:f, :u, :r, :d, :b, :n)
        """), dict(f=source_file, u=source_url, r=retrieved_on,
                   d=data_as_of, b=reporting_basis, n=notes))
        row = conn.execute(text(
            "SELECT source_id FROM source_metadata ORDER BY source_id DESC LIMIT 1"
        )).fetchone()
        return int(row[0])
