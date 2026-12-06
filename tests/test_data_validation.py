from src import data_validation as dv
import pandas as pd


def test_validate_cgtmse_state_clean_ok():
    df = pd.DataFrame({
        "state_code":         ["GJ", "MH"],
        "state_name":         ["GUJARAT", "MAHARASHTRA"],
        "guarantees_count":   [100, 200],
        "amount_approved_cr": [1000.0, 2000.0],
    })
    assert dv.validate_cgtmse_state(df) == []


def test_validate_cgtmse_state_flags_duplicates_and_negatives():
    df = pd.DataFrame({
        "state_code":         ["GJ", "GJ", "MH"],
        "state_name":         ["GUJARAT", "GUJARAT", "MAHARASHTRA"],
        "guarantees_count":   [100, 100, 200],
        "amount_approved_cr": [1000.0, 1000.0, -5.0],
    })
    issues = dv.validate_cgtmse_state(df)
    assert any("duplicate_state_rows" in i for i in issues)
    assert any("negative_values"      in i for i in issues)


def test_validate_eclgs_catches_msme_over_total():
    df = pd.DataFrame({
        "total_guarantees_issued": [100],
        "total_amount_cr":         [1000.0],
        "msme_guarantees_issued":  [150],  # impossible
        "msme_amount_cr":          [500.0],
    })
    issues = dv.validate_eclgs(df)
    assert any("msme_count_over_total" in i for i in issues)
