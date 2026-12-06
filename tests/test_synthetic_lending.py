import pandas as pd
from src.synthetic_lending import generate
from src.lending_analytics import kpi_summary, funnel_summary


def test_synthetic_lifecycle_is_consistent():
    df = generate(250, 7)
    assert len(df) == 250 and df.application_id.is_unique
    rejected = df.application_status.eq("Rejected")
    assert (df.loc[rejected, "disbursed_loan_amount"] == 0).all()
    disbursed = df.application_status.eq("Disbursed")
    assert (pd.to_datetime(df.loc[disbursed, "disbursement_date"]) >= pd.to_datetime(df.loc[disbursed, "approval_date"])).all()
    assert (df.approved_loan_amount <= df.requested_loan_amount).all()
    assert (df.repayment_amount_received <= df.repayment_amount_due).all()
    assert (df.outstanding_principal == df.disbursed_loan_amount - df.repayment_amount_received).all()
    assert ((df.days_past_due > 0) == (df.repayment_amount_due > df.repayment_amount_received)).all()
    assert df.customer_id.is_unique


def test_kpis_and_funnel_have_expected_shape():
    df = generate(250, 7)
    assert len(kpi_summary(df)) == 9
    assert funnel_summary(df).iloc[0].applications == 250
