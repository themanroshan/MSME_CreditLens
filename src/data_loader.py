"""Load raw CSVs into pandas DataFrames. Keeps the raw files untouched."""
from __future__ import annotations
import pandas as pd
from pathlib import Path
from . import config


def load_cgtmse_state_current() -> pd.DataFrame:
    """CGTMSE state-wise cumulative (dashboard current snapshot)."""
    p = config.RAW_DIR / "cgtmse_state_cumulative_asof_2026-11.csv"
    return pd.read_csv(p)


def load_cgtmse_state_2023_11_30() -> pd.DataFrame:
    """CGTMSE state-wise cumulative snapshot from PIB 30-Nov-2023."""
    p = config.RAW_DIR / "cgtmse_state_asof_2023-11-30.csv"
    return pd.read_csv(p)


def load_cgtmse_india_totals() -> pd.DataFrame:
    p = config.RAW_DIR / "cgtmse_annual_india_totals.csv"
    return pd.read_csv(p)


def load_eclgs_scheme_snapshot() -> pd.DataFrame:
    p = config.RAW_DIR / "eclgs_scheme_snapshot.csv"
    return pd.read_csv(p)
