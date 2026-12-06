"""Entry point: python -m src.pipeline

1. Load raw CSVs.
2. Clean + standardise.
3. Validate (fail loud, don't silently drop).
4. Write processed CSVs under data/processed/.
5. Load into the configured DB (SQLite by default, MySQL when env is set).
6. Write a data-quality report to reports/DATA_QUALITY_REPORT.md.
"""
from __future__ import annotations
import sys
import pandas as pd
from datetime import date
from pathlib import Path
from sqlalchemy import text

from . import config, data_loader, data_cleaning, data_validation, database, synthetic_lending
from .lending_analytics import kpi_summary


REGIONS_ORDER = ["NORTH", "SOUTH", "EAST", "WEST", "NE", "CENTRAL"]


def _ensure_dirs() -> None:
    for d in (config.PROCESSED_DIR, config.REPORTS_DIR):
        Path(d).mkdir(parents=True, exist_ok=True)


def _reset_managed_tables(engine) -> None:
    """Clear only ETL-managed tables in child-to-parent order.

    This makes a MySQL refresh safe with foreign keys enabled and preserves
    any unrelated tables in the configured database.
    """
    tables = ["fact_eclgs_scheme_snapshot", "fact_cgtmse_india_timeline",
              "fact_cgtmse_state_cumulative", "source_metadata",
              "dim_scheme", "dim_financial_year", "dim_state"]
    with engine.begin() as conn:
        for table in tables:
            conn.execute(text(f"DELETE FROM {table}"))


def load_dim_state(engine) -> None:
    rows = []
    seen = set()
    for _, (code, canon, typ, region) in data_cleaning.STATE_CANON.items():
        if code in seen:
            continue
        seen.add(code)
        rows.append(dict(state_code=code, state_name=canon, state_type=typ, region=region))
    df = pd.DataFrame(rows)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM dim_state"))
    df.to_sql("dim_state", engine, if_exists="append", index=False)


def load_dim_scheme(engine) -> None:
    rows = [
        dict(scheme_code="CGTMSE",        scheme_name="Credit Guarantee Scheme for Micro and Small Enterprises",
             operator="CGTMSE Trust / SIDBI", launched_on="2000-08-30", closed_on=None),
        dict(scheme_code="ECLGS_1_0",     scheme_name="Emergency Credit Line Guarantee Scheme 1.0 (incl. Extension)",
             operator="NCGTC / DFS",   launched_on="2020-05-23", closed_on="2023-03-31"),
        dict(scheme_code="ECLGS_1_TO_4",  scheme_name="Emergency Credit Line Guarantee Scheme (aggregate 1.0 - 4.0)",
             operator="NCGTC / DFS",   launched_on="2020-05-23", closed_on="2023-03-31"),
        dict(scheme_code="ECLGS_5_0",     scheme_name="Emergency Credit Line Guarantee Scheme 5.0",
             operator="NCGTC / DFS",   launched_on="2026-05-05", closed_on=None),
    ]
    df = pd.DataFrame(rows)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM dim_scheme"))
    df.to_sql("dim_scheme", engine, if_exists="append", index=False)


def load_dim_fy(engine) -> None:
    rows = []
    for yr in range(2020, 2027):
        fy = f"FY{yr}-{str(yr+1)[-2:]}"
        rows.append(dict(fy_code=fy,
                         fy_start_date=f"{yr}-04-01",
                         fy_end_date=f"{yr+1}-03-31"))
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM dim_financial_year"))
    pd.DataFrame(rows).to_sql("dim_financial_year", engine, if_exists="append", index=False)


def run() -> dict:
    _ensure_dirs()
    engine = database.make_engine()
    database.init_schema(engine)
    _reset_managed_tables(engine)

    load_dim_state(engine)
    load_dim_scheme(engine)
    load_dim_fy(engine)

    # ---- CGTMSE state (current) ----
    raw = data_loader.load_cgtmse_state_current()
    cleaned = data_cleaning.clean_cgtmse_state(raw)
    issues_state = data_validation.validate_cgtmse_state(cleaned)

    # Drop rows missing data (pending_transcription) when writing to DB.
    have_data = cleaned.dropna(subset=["state_code", "amount_approved_cr", "guarantees_count"]).copy()
    have_data["data_as_of"] = str(date(2025, 7, 14))

    src_id = database.upsert_source(
        engine,
        source_file="cgtmse_state_cumulative_asof_2026-11.csv",
        source_url="https://dashboard.msme.gov.in/cgtmse.aspx",
        retrieved_on="2025-07-14",
        data_as_of="2025-07-14",
        reporting_basis="CUMULATIVE",
        notes="Transcribed from MSME Dashboard CGTMSE page (overall CGS I+II+III)",
    )
    have_data["source_id"] = src_id

    with engine.begin() as conn:
        conn.execute(text("DELETE FROM fact_cgtmse_state_cumulative WHERE data_as_of = :d"),
                     dict(d=str(date(2025, 7, 14))))
    have_data[["state_code", "data_as_of", "guarantees_count",
               "amount_approved_cr", "source_id"]].to_sql(
        "fact_cgtmse_state_cumulative", engine, if_exists="append", index=False
    )

    cleaned.to_csv(config.PROCESSED_DIR / "cgtmse_state_current_clean.csv", index=False)

    # ---- CGTMSE state 30-Nov-2023 snapshot ----
    raw2 = data_loader.load_cgtmse_state_2023_11_30()
    cleaned2 = data_cleaning.clean_cgtmse_state(raw2)
    have2 = cleaned2.dropna(subset=["state_code", "amount_approved_cr"]).copy()
    have2["data_as_of"] = "2023-11-30"
    src2 = database.upsert_source(
        engine,
        source_file="cgtmse_state_asof_2023-11-30.csv",
        source_url="https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=1986183",
        retrieved_on="2026-11-27",
        data_as_of="2023-11-30",
        reporting_basis="CUMULATIVE",
        notes="PIB press release Annexure-I",
    )
    have2["source_id"] = src2
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM fact_cgtmse_state_cumulative WHERE data_as_of = :d"),
                     dict(d="2023-11-30"))
    # count may be null for Maharashtra/UP/Gujarat partial rows -> allowed
    have2[["state_code", "data_as_of", "guarantees_count",
           "amount_approved_cr", "source_id"]].to_sql(
        "fact_cgtmse_state_cumulative", engine, if_exists="append", index=False
    )

    # ---- CGTMSE India totals ----
    raw3 = data_loader.load_cgtmse_india_totals()
    raw3 = raw3.rename(columns={"source_url": "src_url"}).copy()
    src3 = database.upsert_source(
        engine, source_file="cgtmse_annual_india_totals.csv",
        source_url="https://www.pib.gov.in/",
        retrieved_on="2026-11-27", data_as_of=None,
        reporting_basis="ANNUAL",
        notes="PIB press releases — India-level totals",
    )
    tl = pd.DataFrame({
        "data_as_of": raw3["as_of_date"],
        "fy_code":    raw3["financial_year"].map(
            lambda x: data_cleaning.standardise_fy(str(x).split("_")[0])
                      if isinstance(x, str) and x[:2].upper() == "FY" else None),
        "cumulative_guarantees": raw3["cumulative_guarantees"].map(data_cleaning.clean_count),
        "cumulative_amount_cr":  raw3["cumulative_amount_cr"].map(data_cleaning.clean_amount),
        "period_amount_cr":      pd.NA,
        "source_id":             src3,
        "notes":                 raw3["notes"],
    })
    period_rows = raw3["financial_year"].isin(["FY2023-24_H1", "FY2022-23_full"])
    tl.loc[period_rows, "period_amount_cr"] = tl.loc[period_rows, "cumulative_amount_cr"]
    tl.loc[period_rows, "cumulative_amount_cr"] = None
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM fact_cgtmse_india_timeline"))
    tl.to_sql("fact_cgtmse_india_timeline", engine, if_exists="append", index=False)

    # ---- ECLGS ----
    raw4 = data_loader.load_eclgs_scheme_snapshot()
    issues_eclgs = data_validation.validate_eclgs(raw4)
    src4 = database.upsert_source(
        engine, source_file="eclgs_scheme_snapshot.csv",
        source_url="https://www.financialservices.gov.in/eclgs",
        retrieved_on="2026-11-27", data_as_of=None,
        reporting_basis="SNAPSHOT",
        notes="DFS ECLGS page + PIB written answers",
    )
    scheme_map = {"ECLGS 1.0 and 1.0 Extension": "ECLGS_1_0",
                  "ECLGS Total 1.0-4.0":         "ECLGS_1_TO_4",
                  "ECLGS 5.0":                   "ECLGS_5_0"}
    raw4["scheme_code"] = raw4["scheme_version"].map(scheme_map)
    with engine.begin() as conn:
        id_map = {r[0]: r[1] for r in conn.execute(
            text("SELECT scheme_code, scheme_id FROM dim_scheme")).fetchall()}
    raw4["scheme_id"]   = raw4["scheme_code"].map(id_map)
    raw4["source_id"]   = src4
    raw4 = raw4.dropna(subset=["scheme_id"])
    cols = ["scheme_id", "as_of_date", "total_guarantees_issued", "total_amount_cr",
            "msme_guarantees_issued", "msme_amount_cr", "source_id", "notes"]
    out = raw4[cols].rename(columns={"as_of_date": "data_as_of"})
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM fact_eclgs_scheme_snapshot"))
    out.to_sql("fact_eclgs_scheme_snapshot", engine, if_exists="append", index=False)

    # ---- Separate synthetic lending-product module ----
    # Kept outside the public-data facts: it is illustrative and must never be
    # combined with CGTMSE/ECLGS results as if it were observed lender data.
    lending = synthetic_lending.generate()
    lending_path = synthetic_lending.export()
    lending_kpis = kpi_summary(lending)
    lending_kpis.to_csv(config.PROCESSED_DIR / "synthetic_lending_kpis.csv", index=False)

    report = {
        "cgtmse_state_current": {
            "rows_raw":     int(len(raw)),
            "rows_clean":   int(len(cleaned)),
            "rows_loaded":  int(len(have_data)),
            "rows_pending": int(cleaned["amount_approved_cr"].isna().sum()),
            "issues":       issues_state,
        },
        "cgtmse_state_2023_11_30": {
            "rows_raw":    int(len(raw2)),
            "rows_loaded": int(len(have2)),
        },
        "cgtmse_india_timeline": {
            "rows_loaded": int(len(tl)),
        },
        "eclgs": {
            "rows_raw":    int(len(raw4)),
            "rows_loaded": int(len(out)),
            "issues":      issues_eclgs,
        },
        "synthetic_lending_product": {
            "rows_generated": int(len(lending)),
            "output": str(lending_path.relative_to(config.ROOT)),
            "seed": synthetic_lending.SEED,
            "note": "Synthetic, reproducible data; not public or lender performance data.",
        },
    }
    _write_dq_report(report)
    return report


def _write_dq_report(report: dict) -> None:
    lines = ["# Data Quality Report\n",
             f"Generated: {date.today().isoformat()}\n"]
    for section, body in report.items():
        lines.append(f"## {section}")
        for k, v in body.items():
            lines.append(f"- **{k}**: {v}")
        lines.append("")
    (config.REPORTS_DIR / "DATA_QUALITY_REPORT.md").write_text("\n".join(lines))


if __name__ == "__main__":
    out = run()
    import json
    print(json.dumps(out, indent=2, default=str))
    # Non-zero exit if there are structural issues
    hard = any("unresolved_state_names" in i
               for section in out.values()
               for i in section.get("issues", []))
    sys.exit(1 if hard else 0)
