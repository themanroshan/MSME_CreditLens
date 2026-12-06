"""Build excel/MSME_CreditLens_Analysis.xlsx using openpyxl.

Sheets:
  - Executive Summary
  - CGTMSE Raw Data
  - CGTMSE Cleaned Data
  - State Analysis
  - Financial Year Analysis
  - Claims Analysis
  - ECLGS Analysis
  - KPI Definitions
  - Data Quality
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

from . import config, data_loader, data_cleaning, analytics, synthetic_lending
from .lending_analytics import kpi_summary, funnel_summary


HEADER_FILL  = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT  = Font(color="FFFFFF", bold=True)
TITLE_FONT   = Font(size=14, bold=True, color="1F4E79")
THIN         = Side(style="thin", color="BFBFBF")
BORDER       = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _write_df(ws, df: pd.DataFrame, start_row: int = 1) -> int:
    for i, row in enumerate(dataframe_to_rows(df, index=False, header=True)):
        for j, value in enumerate(row, start=1):
            cell = ws.cell(row=start_row + i, column=j, value=value)
            if i == 0:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(horizontal="center")
            cell.border = BORDER
    for col in ws.columns:
        max_len = max((len(str(c.value)) for c in col if c.value is not None), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 42)
    return start_row + len(df) + 1


def build() -> Path:
    config.EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    out_path = config.EXCEL_DIR / "MSME_CreditLens_Analysis.xlsx"

    raw   = data_loader.load_cgtmse_state_current()
    clean = data_cleaning.clean_cgtmse_state(raw)
    have  = clean.dropna(subset=["amount_approved_cr"]).copy()
    eclgs = data_loader.load_eclgs_scheme_snapshot()
    india = data_loader.load_cgtmse_india_totals()

    wb = Workbook()
    # --- Executive Summary ---
    ws = wb.active
    ws.title = "Executive Summary"
    ws["A1"] = "MSME CreditLens — Executive Summary"
    ws["A1"].font = TITLE_FONT
    ws["A3"] = "Metric";                 ws["B3"] = "Value";         ws["C3"] = "Note"
    for cell in ws["A3:C3"][0]:
        cell.fill = HEADER_FILL; cell.font = HEADER_FONT
    kpis = [
        ("States with verified data (current snapshot)",
            int(have["state_code"].notna().sum()),
            "Pending-transcription rows excluded"),
        ("Total CGTMSE guarantees — verified (count)",
            int(have["guarantees_count"].sum()),
            "Sum of verified state rows (cumulative since 2000)"),
        ("Total CGTMSE amount — verified (₹ Cr)",
            float(have["amount_approved_cr"].sum()),
            "Sum of verified state rows (cumulative since 2000)"),
        ("India-level cumulative as on 30-Nov-2023 (₹ Cr)",
            533587,
            "PIB PRID 1986183"),
        ("ECLGS 1.0–4.0 total guaranteed amount (₹ Cr)",
            368000,
            "Approx, DFS/PIB — scheme closed 31-Mar-2023"),
        ("ECLGS 5.0 guaranteed amount as on 20-Aug-2026 (₹ Cr)",
            250024,
            "PIB PRID 2306876"),
    ]
    for i, (m, v, n) in enumerate(kpis, start=4):
        ws.cell(row=i, column=1, value=m).border = BORDER
        ws.cell(row=i, column=2, value=v).border = BORDER
        ws.cell(row=i, column=3, value=n).border = BORDER
    for c, w in zip("ABC", (55, 22, 55)):
        ws.column_dimensions[c].width = w

    # --- CGTMSE Raw Data ---
    _write_df(wb.create_sheet("CGTMSE Raw Data"), raw)

    # --- CGTMSE Cleaned Data ---
    _write_df(wb.create_sheet("CGTMSE Cleaned Data"), clean)

    # --- State Analysis ---
    ws = wb.create_sheet("State Analysis")
    top10 = analytics.top_n_states_by_amount(have, 10)
    ws["A1"] = "Top 10 states by CGTMSE cumulative amount (₹ Cr)"; ws["A1"].font = TITLE_FONT
    _write_df(ws, top10[["state_name", "guarantees_count", "amount_approved_cr"]], start_row=3)
    r = 3 + len(top10) + 3
    ws.cell(row=r, column=1, value="Region-wise share").font = TITLE_FONT
    _write_df(ws, analytics.region_share(have), start_row=r + 2)

    # --- Financial Year Analysis ---
    _write_df(wb.create_sheet("Financial Year Analysis"), india)

    # --- Claims Analysis ---
    ws = wb.create_sheet("Claims Analysis")
    ws["A1"] = "Claims Analysis"; ws["A1"].font = TITLE_FONT
    ws["A3"] = ("CGTMSE publishes claims-settled totals in its annual report but the dashboard "
                "does not expose a state-wise claims table. See reports/MSME_CREDITLENS_BUSINESS_REPORT.md §Limitations.")

    # --- ECLGS Analysis ---
    eclgs_share = analytics.eclgs_msme_share(eclgs)
    _write_df(wb.create_sheet("ECLGS Analysis"), eclgs_share)

    # --- KPI Definitions ---
    ws = wb.create_sheet("KPI Definitions")
    kpi_defs = pd.DataFrame([
        ("Total Guarantee Cases",        "SUM(guarantees_count)",             "count",  "CUMULATIVE — since 2000"),
        ("Total Guarantee Amount",       "SUM(amount_approved_cr)",           "₹ Cr",   "CUMULATIVE — since 2000"),
        ("Average Amount per Case",      "amount_approved_cr / guarantees_count", "₹ Cr", "Proxy for ticket size"),
        ("State Share of Amount",        "state_amount / total_amount × 100", "%",      "Of verified state total"),
        ("Region Share",                 "region_amount / total × 100",       "%",      "6 regions"),
        ("Top-5 Concentration",          "sum(top5) / total × 100",           "%",      "Market concentration indicator"),
        ("ECLGS MSME Share — Count",     "msme_guarantees / total × 100",     "%",      "Per scheme version"),
        ("ECLGS MSME Share — Amount",    "msme_amount / total_amount × 100",  "%",      "Per scheme version"),
    ], columns=["KPI", "Formula", "Unit", "Notes"])
    _write_df(ws, kpi_defs)

    # --- Data Quality ---
    ws = wb.create_sheet("Data Quality")
    ws["A1"] = "Data Quality Summary"; ws["A1"].font = TITLE_FONT
    verified = int(have["state_code"].notna().sum())
    pending = int(clean["amount_approved_cr"].isna().sum())
    dq = pd.DataFrame([
        ("Verified state rows",  verified),
        ("Pending transcription state rows", pending),
        ("Negative amount rows", int((have["amount_approved_cr"] < 0).sum())),
        ("Duplicate state_code", int(have.duplicated("state_code").sum())),
    ], columns=["Check", "Value"])
    _write_df(ws, dq, start_row=3)

    # --- Synthetic Lending KPI / Funnel ---
    lending = synthetic_lending.generate()
    ws = wb.create_sheet("Lending KPI - Synthetic")
    ws["A1"] = "Synthetic lending-product KPI summary — illustrative only"; ws["A1"].font = TITLE_FONT
    _write_df(ws, kpi_summary(lending), start_row=3)
    ws = wb.create_sheet("Lending Funnel - Synthetic")
    ws["A1"] = "Synthetic application funnel — illustrative only"; ws["A1"].font = TITLE_FONT
    _write_df(ws, funnel_summary(lending), start_row=3)

    wb.save(out_path)
    return out_path


if __name__ == "__main__":
    p = build()
    print(f"Wrote: {p}")
