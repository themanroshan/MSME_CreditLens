"""Validation rules run after cleaning, before loading to DB.
Each function returns a list of issue strings (empty list = clean)."""
from __future__ import annotations
import pandas as pd
from typing import List


def validate_cgtmse_state(df: pd.DataFrame) -> List[str]:
    issues: List[str] = []
    if df.empty:
        issues.append("empty_frame")
        return issues
    required = {"state_code", "state_name", "guarantees_count", "amount_approved_cr"}
    missing = required - set(df.columns)
    if missing:
        issues.append(f"missing_columns:{sorted(missing)}")

    unresolved = df[df["state_code"].isna()]["state_name"].tolist()
    if unresolved:
        issues.append(f"unresolved_state_names:{unresolved}")

    neg = df[(df["amount_approved_cr"].fillna(0) < 0) | (df["guarantees_count"].fillna(0) < 0)]
    if len(neg):
        issues.append(f"negative_values:{len(neg)}")

    dup = df.dropna(subset=["state_code"]).duplicated(subset=["state_code"]).sum()
    if dup:
        issues.append(f"duplicate_state_rows:{int(dup)}")

    return issues


def validate_eclgs(df: pd.DataFrame) -> List[str]:
    issues: List[str] = []
    if df.empty:
        issues.append("empty_frame")
        return issues
    # MSME subset should never exceed total
    over_count  = df[(df["msme_guarantees_issued"].fillna(0) > df["total_guarantees_issued"].fillna(0))
                     & df["msme_guarantees_issued"].notna()]
    over_amount = df[(df["msme_amount_cr"].fillna(0) > df["total_amount_cr"].fillna(0))
                     & df["msme_amount_cr"].notna()]
    if len(over_count):
        issues.append(f"msme_count_over_total:{len(over_count)}")
    if len(over_amount):
        issues.append(f"msme_amount_over_total:{len(over_amount)}")
    return issues
