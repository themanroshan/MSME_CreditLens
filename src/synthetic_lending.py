"""Create a reproducible, explicitly synthetic MSME lending dataset.

The data supports funnel and portfolio exercises only.  It is not borrower
data, a benchmark, or evidence of industry performance.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from . import config

SEED = 20261127
N_APPLICATIONS = 7_500
STATES = ["MAHARASHTRA", "KARNATAKA", "TAMIL NADU", "GUJARAT", "UTTAR PRADESH", "TELANGANA", "RAJASTHAN", "WEST BENGAL"]
CITIES = {"MAHARASHTRA": ["Mumbai", "Pune"], "KARNATAKA": ["Bengaluru", "Mysuru"], "TAMIL NADU": ["Chennai", "Coimbatore"], "GUJARAT": ["Ahmedabad", "Surat"], "UTTAR PRADESH": ["Lucknow", "Noida"], "TELANGANA": ["Hyderabad", "Warangal"], "RAJASTHAN": ["Jaipur", "Udaipur"], "WEST BENGAL": ["Kolkata", "Siliguri"]}
INDUSTRIES = ["Retail", "Manufacturing", "Food services", "Professional services", "Wholesale", "Healthcare"]
CHANNELS = ["Digital paid", "Organic", "Partner referral", "Existing customer", "Field sales"]


def generate(n: int = N_APPLICATIONS, seed: int = SEED) -> pd.DataFrame:
    """Return lifecycle-consistent synthetic applications at one row per application."""
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime("2024-04-01") + pd.to_timedelta(rng.integers(0, 730, n), unit="D")
    state = rng.choice(STATES, n, p=[.20, .14, .13, .13, .14, .10, .08, .08])
    turnover = np.round(rng.lognormal(np.log(32), .65, n), 2)  # ₹ lakh, deliberately illustrative
    requested = np.round(np.clip(turnover * rng.uniform(.12, .42, n), 1, 70) * 100000, -3)
    kyc = rng.choice(["Completed", "Pending", "Failed"], n, p=[.82, .13, .05])
    docs = np.where(kyc == "Completed", rng.choice(["Verified", "Pending", "Failed"], n, p=[.83, .12, .05]), "Not started")
    assess = np.where(docs == "Verified", rng.choice(["Approved", "Declined", "Pending"], n, p=[.70, .22, .08]), "Not assessed")
    status = np.where(assess == "Approved", rng.choice(["Disbursed", "Approved not disbursed"], n, p=[.90, .10]),
                      np.where(assess == "Declined", "Rejected", np.where(kyc == "Pending", "KYC pending", "Abandoned")))
    approved = np.where(np.isin(status, ["Disbursed", "Approved not disbursed"]), np.round(requested * rng.uniform(.65, 1, n), -3), 0)
    approval_days = rng.integers(1, 9, n)
    approval_date = pd.Series(dates + pd.to_timedelta(approval_days, unit="D")).where(np.isin(status, ["Disbursed", "Approved not disbursed"]))
    disb_date = pd.Series(approval_date + pd.to_timedelta(rng.integers(1, 6, n), unit="D")).where(status == "Disbursed")
    disbursed = np.where(status == "Disbursed", approved, 0)
    dpd = np.where(status == "Disbursed", rng.choice([0, 1, 15, 45, 95], n, p=[.78, .08, .07, .05, .02]), 0)
    outstanding = np.where(status == "Disbursed", np.round(disbursed * rng.uniform(.15, .88, n), -2), 0)
    due = np.where(status == "Disbursed", np.round(np.maximum(disbursed - outstanding, 0) * rng.uniform(.05, .22, n), -2), 0)
    received = np.where(status == "Disbursed", np.round(due * np.where(dpd > 30, rng.uniform(.15, .75, n), rng.uniform(.90, 1, n)), -2), 0)
    # Principal-only cumulative repayment snapshot: current loans have paid
    # all principal due; delinquent loans retain an unpaid scheduled balance.
    received = np.where(dpd == 0, due, np.minimum(received, due - 1))
    received = np.maximum(received, 0)
    outstanding = disbursed - received
    rejection = np.where(status == "Rejected", rng.choice(["Credit policy", "Insufficient documents", "Business vintage", "Eligibility"], n), None)
    return pd.DataFrame({
        "application_id": [f"APP{seed % 10000:04d}{i:05d}" for i in range(1, n + 1)],
        "customer_id": [f"CUST{i:06d}" for i in range(1, n + 1)],
        "application_date": dates.date, "state": state, "city": [rng.choice(CITIES[x]) for x in state],
        "industry": rng.choice(INDUSTRIES, n), "business_category": rng.choice(["Micro", "Small"], n, p=[.7, .3]),
        "business_vintage_years": rng.integers(1, 16, n), "acquisition_channel": rng.choice(CHANNELS, n),
        "annual_turnover_lakh": turnover, "requested_loan_amount": requested, "kyc_status": kyc,
        "document_verification_status": docs, "credit_assessment_status": assess, "application_status": status,
        "rejection_reason": rejection, "approval_date": approval_date.dt.date, "approved_loan_amount": approved,
        "disbursement_date": disb_date.dt.date, "disbursed_loan_amount": disbursed, "loan_tenure_months": np.where(disbursed > 0, rng.choice([12, 18, 24, 36], n), 0),
        "interest_rate_pct": np.where(disbursed > 0, np.round(rng.uniform(14, 25, n), 2), 0), "outstanding_principal": outstanding,
        "repayment_amount_due": due, "repayment_amount_received": received, "days_past_due": dpd,
        "customer_segment": np.where(turnover >= np.median(turnover), "Established", "Emerging"), "repeat_borrower": rng.choice(["Yes", "No"], n, p=[.24, .76]),
    })


def export(n: int = N_APPLICATIONS, seed: int = SEED, path: Path | None = None) -> Path:
    path = path or config.PROCESSED_DIR / "synthetic_loan_applications.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    generate(n=n, seed=seed).to_csv(path, index=False)
    return path


if __name__ == "__main__":
    print(export())
