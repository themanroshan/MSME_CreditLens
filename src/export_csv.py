"""Export all database tables to CSV for Power BI import.

Usage:
    python -m src.export_csv

Reads from whatever database is configured in .env (MySQL or SQLite).
Writes one CSV per table to data/processed/powerbi/.
"""
from __future__ import annotations
import pandas as pd
from pathlib import Path
from sqlalchemy import text
from . import config
from .database import make_engine

TABLES = [
    "dim_state",
    "dim_scheme",
    "dim_financial_year",
    "fact_cgtmse_state_cumulative",
    "fact_cgtmse_india_timeline",
    "fact_eclgs_scheme_snapshot",
    "source_metadata",
]

OUT_DIR = config.PROCESSED_DIR / "powerbi"


def run() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    engine = make_engine()

    for table in TABLES:
        with engine.connect() as conn:
            df = pd.read_sql(text(f"SELECT * FROM {table}"), conn)
        out_path = OUT_DIR / f"{table}.csv"
        df.to_csv(out_path, index=False)
        print(f"  {table:40s} -> {len(df):>5} rows -> {out_path.name}")

    # Product-performance source is intentionally generated separately from
    # public scheme data and imported into Power BI as its own module.
    synthetic_path = config.PROCESSED_DIR / "synthetic_loan_applications.csv"
    if synthetic_path.exists():
        print(f"  {'synthetic_loan_applications':40s} -> {len(pd.read_csv(synthetic_path)):>5} rows -> {synthetic_path.name}")

    print(f"\nAll CSVs written to: {OUT_DIR}")


if __name__ == "__main__":
    run()
