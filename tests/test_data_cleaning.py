from src import data_cleaning as dc
import pandas as pd


def test_canonicalise_state_known():
    code, canon, typ, region = dc.canonicalise_state("Tamilnadu")
    assert code == "TN"
    assert canon == "TAMIL NADU"
    assert typ == "STATE"
    assert region == "SOUTH"


def test_canonicalise_state_unknown():
    assert dc.canonicalise_state("Atlantis") is None


def test_canonicalise_state_variants():
    assert dc.canonicalise_state("Orissa")[0] == "OD"
    assert dc.canonicalise_state("pondicherry")[0] == "PY"
    assert dc.canonicalise_state("J & K")[0] == "JK"


def test_clean_amount_variants():
    assert dc.clean_amount("1,06,893") == 106893.0
    assert dc.clean_amount(" ₹ 500 ") == 500.0
    assert dc.clean_amount("") is None
    assert dc.clean_amount(None) is None


def test_clean_count_handles_commas():
    assert dc.clean_count("79,53,694") == 7953694


def test_standardise_fy():
    assert dc.standardise_fy("FY2023-24") == "FY2023-24"
    assert dc.standardise_fy("2023-24")   == "FY2023-24"
    assert dc.standardise_fy("2023-2024") == "FY2023-24"
    assert dc.standardise_fy("gibberish") is None


def test_clean_cgtmse_state_adds_columns():
    df = pd.DataFrame({
        "state_name":           ["Gujarat",  "Pondicherry", "Atlantis"],
        "guarantees_count":     ["669,743",  "1,000",       "5"],
        "amount_approved_cr":   ["117,738",  "40",          "1"],
    })
    out = dc.clean_cgtmse_state(df)
    assert out.loc[0, "state_code"] == "GJ"
    assert out.loc[0, "amount_approved_cr"] == 117738.0
    assert out.loc[1, "state_code"] == "PY"
    assert out.loc[2, "state_code"] is None or pd.isna(out.loc[2, "state_code"])
