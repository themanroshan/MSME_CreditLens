"""Reusable analytical functions. Thin wrappers around pandas so the same
logic can be tested in pytest and re-used by excel_export.py."""
from __future__ import annotations
import pandas as pd


def top_n_states_by_amount(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return (df.dropna(subset=["amount_approved_cr"])
              .sort_values("amount_approved_cr", ascending=False)
              .head(n)
              .reset_index(drop=True))


def region_share(df: pd.DataFrame) -> pd.DataFrame:
    g = (df.dropna(subset=["amount_approved_cr", "region"])
           .groupby("region", as_index=False)
           .agg(cases=("guarantees_count", "sum"),
                amount_cr=("amount_approved_cr", "sum")))
    total = g["amount_cr"].sum()
    g["pct_share"] = (g["amount_cr"] / total * 100).round(2) if total else 0.0
    return g.sort_values("amount_cr", ascending=False).reset_index(drop=True)


def average_ticket_size(df: pd.DataFrame) -> pd.DataFrame:
    d = df.dropna(subset=["guarantees_count", "amount_approved_cr"]).copy()
    d = d[d["guarantees_count"] > 0]
    d["avg_amount_per_case_cr"] = (d["amount_approved_cr"] / d["guarantees_count"]).round(4)
    return d[["state_name", "guarantees_count", "amount_approved_cr",
              "avg_amount_per_case_cr"]].sort_values(
        "avg_amount_per_case_cr", ascending=False
    ).reset_index(drop=True)


def eclgs_msme_share(df: pd.DataFrame) -> pd.DataFrame:
    """Add MSME share columns to the ECLGS snapshot."""
    out = df.copy()
    out["msme_share_count_pct"] = (
        out["msme_guarantees_issued"] / out["total_guarantees_issued"] * 100
    ).round(2)
    out["msme_share_amount_pct"] = (
        out["msme_amount_cr"] / out["total_amount_cr"] * 100
    ).round(2)
    return out


def concentration_ratio(df: pd.DataFrame, top: int = 5) -> float:
    """Share of total ₹Cr that sits in the top-N states."""
    d = df.dropna(subset=["amount_approved_cr"])
    if d.empty:
        return 0.0
    total = d["amount_approved_cr"].sum()
    top_n = d.sort_values("amount_approved_cr", ascending=False).head(top)["amount_approved_cr"].sum()
    return round(100 * top_n / total, 2) if total else 0.0
