from src import analytics as a
import pandas as pd


def _sample():
    return pd.DataFrame({
        "state_name":         ["GUJARAT","KARNATAKA","DELHI","GOA","MAHARASHTRA"],
        "region":             ["WEST","SOUTH","NORTH","WEST","WEST"],
        "guarantees_count":   [669743,988086,281620,46375,900000],
        "amount_approved_cr": [117738.0,100893.0,56441.0,4553.0,150000.0],
    })


def test_top_n_states_by_amount():
    out = a.top_n_states_by_amount(_sample(), n=3)
    assert list(out["state_name"]) == ["MAHARASHTRA", "GUJARAT", "KARNATAKA"]


def test_region_share_sums_to_100():
    out = a.region_share(_sample())
    assert abs(out["pct_share"].sum() - 100.0) < 0.1


def test_concentration_ratio():
    assert a.concentration_ratio(_sample(), top=2) > 50  # top 2 dominate
    assert a.concentration_ratio(pd.DataFrame({"amount_approved_cr": []})) == 0.0


def test_average_ticket_size_sorted():
    out = a.average_ticket_size(_sample())
    assert out.iloc[0]["avg_amount_per_case_cr"] >= out.iloc[-1]["avg_amount_per_case_cr"]


def test_eclgs_msme_share_adds_columns():
    df = pd.DataFrame({
        "scheme_version":            ["ECLGS 1.0"],
        "total_guarantees_issued":   [1000],
        "total_amount_cr":           [100.0],
        "msme_guarantees_issued":    [900],
        "msme_amount_cr":            [80.0],
    })
    out = a.eclgs_msme_share(df)
    assert out.loc[0, "msme_share_count_pct"]  == 90.0
    assert out.loc[0, "msme_share_amount_pct"] == 80.0
