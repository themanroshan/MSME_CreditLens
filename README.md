# MSME CreditLens

A data analytics project on India's MSME credit guarantee schemes — CGTMSE and ECLGS — plus a synthetic lending product dataset for portfolio analysis practice.

Built as a portfolio project to demonstrate data analyst skills.

---

## What I built

- Python ETL pipeline that loads 4 public government datasets into MySQL
- Synthetic loan application dataset (7,500 records) for funnel and portfolio analysis
- MySQL star schema with 35 analytical queries
- Excel workbook with 9 sheets
- Power BI dashboard with 4 pages
- 20 automated tests

---

## Two modules

| Module | Data | Purpose |
|---|---|---|
| Public MSME Credit Intelligence | CGTMSE + ECLGS govt snapshots | Scheme performance, state-level credit distribution |
| Lending Product Performance | 7,500 synthetic applications (seed: 20261127) | Funnel conversion, channel analysis, DPD monitoring |

The synthetic data is generated with a fixed seed — fully reproducible, not real lender data.

---

## Tools Used

- Python 3.12, pandas, SQLAlchemy
- MySQL 8
- Power BI Desktop
- Excel / openpyxl
- pytest

---

## Key Numbers (Public Data)

| Metric | Value |
|---|---|
| Total CGTMSE Guarantees (36 states) | 1,56,29,438 |
| Total Amount Guaranteed | ₹16,48,615 Cr |
| Data as of | July 2025 |

---

## How to run

```powershell
pip install -r requirements.txt
python -m src.pipeline        # loads MySQL + generates synthetic data
python -m src.export_csv      # exports 7 CSVs for Power BI
python -m src.excel_export    # builds Excel workbook
pytest -q                     # 20 tests
```

SQLite is the default. For MySQL, copy `.env.example` to `.env`, fill credentials, run `mysql/01`, `02`, `04` in Workbench, then re-run the pipeline.

---

## Data Sources

| Scheme | URL |
|---|---|
| CGTMSE | https://dashboard.msme.gov.in/cgtmse.aspx |
| ECLGS | https://www.financialservices.gov.in/eclgs |

---

## Disclaimer

Independent student project. Synthetic data is illustrative only — not observations about any real lender, borrower or market. Not affiliated with any government body or lender.
