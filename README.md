# SaaS Revenue & Subscription Analytics

A complete, industry-standard four-week Data Analytics project analyzing Monthly Recurring Revenue (MRR), subscription lifecycle movements, customer & revenue churn, cohort retention, baseline revenue forecasting, and growth efficiency.

> **Important Data Disclosure:** The CSV files in `data/raw/` are **synthetic demonstration records** generated for educational modeling (`2024-01` to `2025-12`). They do not represent real customer or company financials.

---

## Project Architecture & Beginner's Guide

| Folder / File | Purpose |
|---|---|
| `data/raw/` | Immutable source CSVs (`customers`, `subscriptions`, `subscription_events`, `payments`, `marketing_spend`) |
| `data/interim/` | Standardized Week 1 tables (`subscriptions_clean.csv`, `subscription_events_clean.csv`, etc.) |
| `data/processed/` | Power BI & Streamlit ready KPI, snapshot, cohort, forecast, and audit tables |
| `src/ingestion.py` | Loads and validates the presence/dates of all raw CSV files |
| `src/cleaning.py` | Week 1 quality audit: checks IDs, nulls, dates, statuses, currencies, reconciles annual prices vs `payments.csv`, and writes `reports/data_quality_report.md` |
| `src/kpis.py` | Week 2 & 3 metrics: normalizes MRR, builds `monthly_kpis.csv`, `subscription_monthly_snapshots.csv`, `cohort_retention.csv`, and `cohort_retention_by_plan.csv` |
| `src/forecasting.py` | Week 3 analysis: backtests & fits a baseline OLS MRR forecast (`mrr_forecast.csv`) and audits CAC/LTV data gaps (`cac_ltv_audit.json`) |
| `src/reporting.py` | Generates static Seaborn/Matplotlib figures (`reports/figures/`) and `reports/revenue_analysis_report.md` |
| `src/pipeline.py` / `run_pipeline.py` | Orchestrates the entire Week 1–4 pipeline in one command |
| `sql/` | PostgreSQL DDL (`schema.sql`) and analytical queries (`monthly_mrr.sql`, `lifecycle_and_cohorts.sql`) |
| `dashboard/app.py` | 4-page interactive Streamlit dashboard with global Plan, Segment, Channel, and Date filters |
| `notebooks/` | Four step-by-step Jupyter notebooks (`01_data_audit.ipynb` through `04_dashboard_insights.ipynb`) |
| `tests/` | Automated `pytest` suite covering cleaning, KPIs, forecasting, and end-to-end pipeline execution |
| `reports/` | Data dictionary, quality report, final analytical report, Power BI guide, presentation guide, and PNG charts |

---

## Key Metric Definitions & Data Quality Findings

1. **MRR Normalization & Annual Price Reconciliation:**
   - Standard SaaS rule: monthly plans use `recurring_price`; annual plans use `recurring_price / 12`.
   - **Week 1 Audit Catch:** Cross-checking `raw/subscriptions.csv` against `raw/payments.csv` revealed that all `33` annual subscriptions stored the *monthly* rate (`$23.20–$149.00`) in `recurring_price`, whereas `payments.csv` billed `12x` annually (`$278.40–$1,788.00`). `src/cleaning.py` standardizes `recurring_price` in `data/interim/subscriptions_clean.csv` so `annual / 12` yields accurate MRR.
2. **Active Month-End Rule:** A subscription is active at `month_end` when `start_date <= month_end` and `end_date` is blank or `end_date > month_end`.
3. **Expansion & Contraction MRR (Event-Implied):**
   - Out of `35` events in `subscription_events.csv`, `12` occur in `2026` (outside `2024–2025`) and `4` occur after cancellation `end_date`, leaving `20` valid in-window events.
   - Because `payments.csv` was not updated on event dates, Expansion/Contraction MRR is computed from plan list-price deltas adjusted by `discount_rate` and labeled as **event-implied**.
4. **Churn Rates & Cohorts:**
   - **Customer Churn Rate:** `(Customers cancelled in month ∩ prior month active base) / prior month-end active customers * 100`.
   - **Gross Revenue Churn Rate:** `Churned MRR / prior month-end MRR * 100`.
   - **Cohorts:** Grouped by each customer's first subscription `start_date` month.
5. **Why CAC & LTV Are Intentionally Withheld:**
   - `marketing_spend.csv` records only `24` of `96` `(month, acquisition_channel)` pairs (1 channel per month), includes `\$34,725` on `Organic`, and lacks customer attribution keys and gross margin data.

---

## How to Run on Windows (Step-by-Step)

1. **Open PowerShell** and navigate to the project root:
   ```powershell
   cd C:\Users\Aravinda\Downloads\SaaS_Revenue_Subscription_Analytics_Antigravity\SaaS_Revenue_Subscription_Analytics
   ```
2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script execution, run `.\.venv\Scripts\activate.bat` in Command Prompt or `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)*
3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Run the analytics pipeline:**
   ```powershell
   python run_pipeline.py
   ```
5. **Run the automated test suite:**
   ```powershell
   python -m pytest -v
   ```
6. **Launch the interactive Streamlit dashboard:**
   ```powershell
   streamlit run dashboard/app.py
   ```

---

## Power BI & PostgreSQL Setup

- **Power BI:** Follow [reports/power_bi_setup_guide.md](reports/power_bi_setup_guide.md) to import `data/processed/*.csv`, configure DAX measures, and build the 4 dashboard pages.
- **PostgreSQL:** Execute `sql/schema.sql`, load the standardized CSVs from `data/interim/`, and run `sql/monthly_mrr.sql` and `sql/lifecycle_and_cohorts.sql`.

---

## GitHub Upload Instructions

```powershell
git init
git add .
git commit -m "Complete SaaS Revenue & Subscription Analytics project (Weeks 1-4)"
git branch -M main
git remote add origin https://github.com/<your-username>/SaaS-Revenue-Subscription-Analytics.git
git push -u origin main
```
*(Ensure `.venv/` stays excluded via `.gitignore` so virtual environment binaries are not committed.)*
