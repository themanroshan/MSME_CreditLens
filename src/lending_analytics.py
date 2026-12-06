"""Auditable KPI calculations for the synthetic lending module."""
from __future__ import annotations
import pandas as pd


def kpi_summary(df: pd.DataFrame) -> pd.DataFrame:
    total = len(df)
    approved = df["application_status"].isin(["Disbursed", "Approved not disbursed"])
    disbursed = df["application_status"].eq("Disbursed")
    due = df["repayment_amount_due"].sum()
    rows = [
        ("Total applications", total, "Count of unique application IDs"),
        ("KYC completion rate", (df["kyc_status"] == "Completed").mean(), "Completed KYC / applications"),
        ("Approval rate", approved.mean(), "Approved applications / applications"),
        ("Disbursement rate", disbursed.mean(), "Disbursed applications / applications"),
        ("Total disbursed loan amount", df["disbursed_loan_amount"].sum(), "Sum for disbursed applications; not revenue"),
        ("Outstanding principal", df["outstanding_principal"].sum(), "Sum for disbursed applications"),
        ("Collection efficiency", df["repayment_amount_received"].sum() / due if due else 0, "Repayment received / repayment due"),
        ("30+ DPD rate", ((df["days_past_due"] >= 30) & disbursed).sum() / disbursed.sum() if disbursed.any() else 0, "30+ DPD disbursed loans / disbursed loans"),
        ("90+ DPD rate", ((df["days_past_due"] >= 90) & disbursed).sum() / disbursed.sum() if disbursed.any() else 0, "90+ DPD disbursed loans / disbursed loans"),
    ]
    return pd.DataFrame(rows, columns=["kpi", "value", "definition"])


def funnel_summary(df: pd.DataFrame) -> pd.DataFrame:
    approved = df["application_status"].isin(["Disbursed", "Approved not disbursed"])
    disbursed = df["application_status"].eq("Disbursed")
    return pd.DataFrame({"stage": ["Applications", "KYC completed", "Documents verified", "Approved", "Disbursed"], "applications": [len(df), (df.kyc_status == "Completed").sum(), (df.document_verification_status == "Verified").sum(), approved.sum(), disbursed.sum()]})
