"""Standardise state names, financial-year codes, and numeric fields.

All public functions are pure: they take a DataFrame and return a new one.
No disk I/O, no DB calls. This makes them easy to unit-test.
"""
from __future__ import annotations
import re
import pandas as pd
from typing import Optional

# Canonical state names + ISO-ish codes + region grouping.
# UT codes are 2-char ('AN','CH','DL','JK','LA','LD','PY','DN'), State codes are 2-char ('MH','UP','TN'...).
STATE_CANON = {
    # name variants (lower, trimmed) -> canonical
    "andaman and nicobar islands":            ("AN", "ANDAMAN AND NICOBAR ISLANDS",       "UT",    "SOUTH"),
    "a & n islands":                          ("AN", "ANDAMAN AND NICOBAR ISLANDS",       "UT",    "SOUTH"),
    "andhra pradesh":                         ("AP", "ANDHRA PRADESH",                    "STATE", "SOUTH"),
    "arunachal pradesh":                      ("AR", "ARUNACHAL PRADESH",                 "STATE", "NE"),
    "assam":                                  ("AS", "ASSAM",                             "STATE", "NE"),
    "bihar":                                  ("BR", "BIHAR",                             "STATE", "EAST"),
    "chandigarh":                             ("CH", "CHANDIGARH",                        "UT",    "NORTH"),
    "chhattisgarh":                           ("CG", "CHHATTISGARH",                      "STATE", "CENTRAL"),
    "dadra and nagar haveli and daman and diu":     ("DN", "DADRA AND NAGAR HAVELI AND DAMAN AND DIU", "UT", "WEST"),
    "the dadra and nagar haveli and daman and diu": ("DN", "DADRA AND NAGAR HAVELI AND DAMAN AND DIU", "UT", "WEST"),
    "delhi":                                  ("DL", "DELHI",                             "UT",    "NORTH"),
    "nct of delhi":                           ("DL", "DELHI",                             "UT",    "NORTH"),
    "goa":                                    ("GA", "GOA",                               "STATE", "WEST"),
    "gujarat":                                ("GJ", "GUJARAT",                           "STATE", "WEST"),
    "haryana":                                ("HR", "HARYANA",                           "STATE", "NORTH"),
    "himachal pradesh":                       ("HP", "HIMACHAL PRADESH",                  "STATE", "NORTH"),
    "jammu and kashmir":                      ("JK", "JAMMU AND KASHMIR",                 "UT",    "NORTH"),
    "j & k":                                  ("JK", "JAMMU AND KASHMIR",                 "UT",    "NORTH"),
    "jharkhand":                              ("JH", "JHARKHAND",                         "STATE", "EAST"),
    "karnataka":                              ("KA", "KARNATAKA",                         "STATE", "SOUTH"),
    "kerala":                                 ("KL", "KERALA",                            "STATE", "SOUTH"),
    "ladakh":                                 ("LA", "LADAKH",                            "UT",    "NORTH"),
    "lakshadweep":                            ("LD", "LAKSHADWEEP",                       "UT",    "SOUTH"),
    "madhya pradesh":                         ("MP", "MADHYA PRADESH",                    "STATE", "CENTRAL"),
    "maharashtra":                            ("MH", "MAHARASHTRA",                       "STATE", "WEST"),
    "manipur":                                ("MN", "MANIPUR",                           "STATE", "NE"),
    "meghalaya":                              ("ML", "MEGHALAYA",                         "STATE", "NE"),
    "mizoram":                                ("MZ", "MIZORAM",                           "STATE", "NE"),
    "nagaland":                               ("NL", "NAGALAND",                          "STATE", "NE"),
    "odisha":                                 ("OD", "ODISHA",                            "STATE", "EAST"),
    "orissa":                                 ("OD", "ODISHA",                            "STATE", "EAST"),
    "puducherry":                             ("PY", "PUDUCHERRY",                        "UT",    "SOUTH"),
    "pondicherry":                            ("PY", "PUDUCHERRY",                        "UT",    "SOUTH"),
    "punjab":                                 ("PB", "PUNJAB",                            "STATE", "NORTH"),
    "rajasthan":                              ("RJ", "RAJASTHAN",                         "STATE", "NORTH"),
    "sikkim":                                 ("SK", "SIKKIM",                            "STATE", "NE"),
    "tamil nadu":                             ("TN", "TAMIL NADU",                        "STATE", "SOUTH"),
    "tamilnadu":                              ("TN", "TAMIL NADU",                        "STATE", "SOUTH"),
    "telangana":                              ("TS", "TELANGANA",                         "STATE", "SOUTH"),
    "tripura":                                ("TR", "TRIPURA",                           "STATE", "NE"),
    "uttar pradesh":                          ("UP", "UTTAR PRADESH",                     "STATE", "NORTH"),
    "uttarakhand":                            ("UK", "UTTARAKHAND",                       "STATE", "NORTH"),
    "west bengal":                            ("WB", "WEST BENGAL",                       "STATE", "EAST"),
}


def _normalise(name: str) -> str:
    return re.sub(r"\s+", " ", str(name).strip().lower()).replace(".", "")


def canonicalise_state(name: str) -> Optional[tuple]:
    """Return (code, canonical_name, type, region) or None if unknown."""
    return STATE_CANON.get(_normalise(name))


def clean_amount(value) -> Optional[float]:
    """Convert amount strings like '1,06,893' or '1.04 lakh crore' -> float ₹ Cr."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).strip()
    if s == "" or s.lower() == "nan":
        return None
    s = s.replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "")
    s = s.replace(" cr", "").replace("Cr", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def clean_count(value) -> Optional[int]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).replace(",", "").strip()
    if s == "" or s.lower() == "nan":
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def clean_cgtmse_state(df: pd.DataFrame) -> pd.DataFrame:
    """Clean a CGTMSE state-wise CSV. Adds state_code, state_type, region."""
    out = df.copy()
    canon = out["state_name"].map(canonicalise_state)
    out["state_code"]  = canon.map(lambda t: t[0] if t else None)
    out["state_name"]  = canon.map(lambda t: t[1] if t else None)
    out["state_type"]  = canon.map(lambda t: t[2] if t else None)
    out["region"]      = canon.map(lambda t: t[3] if t else None)
    out["guarantees_count"]   = out["guarantees_count"].map(clean_count)
    out["amount_approved_cr"] = out["amount_approved_cr"].map(clean_amount)
    return out


def standardise_fy(code: str) -> Optional[str]:
    """Accept 'FY2023-24', '2023-24', '2023-2024' and return canonical 'FY2023-24'."""
    if not code:
        return None
    s = str(code).strip().upper().replace(" ", "")
    s = s.removeprefix("FY")
    m = re.match(r"^(\d{4})-(\d{2,4})$", s)
    if not m:
        return None
    start, end = m.group(1), m.group(2)
    if len(end) == 4:
        end = end[-2:]
    return f"FY{start}-{end}"
