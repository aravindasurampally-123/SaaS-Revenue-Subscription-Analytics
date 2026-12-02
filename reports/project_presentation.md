# Project Presentation Guide — SaaS Revenue & Subscription Analytics

Use this 8-slide structure to walk evaluators through your architecture, data quality discoveries, KPI math, analytical findings, and limitations.

---

## Slide 1: Problem Statement & Business Context
- **Goal:** Build an end-to-end SaaS Revenue & Subscription Analytics platform covering MRR, lifecycle movements, churn, cohort retention, forecasting, and executive BI.
- **Tech Stack:** Python (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `pytest`), PostgreSQL SQL, Jupyter Notebooks, and Power BI.
- **Transparency Note:** Source CSVs are synthetic demo records (`2024-01` to `2025-12`, 180 customers, 180 subscriptions, 1,748 payments).

## Slide 2: Architecture & Data Pipeline
- `data/raw/` (immutable) -> `src/ingestion.py` -> `src/cleaning.py` -> `data/interim/`
- `src/kpis.py` + `src/forecasting.py` -> `data/processed/` (Power BI & Streamlit ready)
- `src/reporting.py` -> `reports/figures/*.png` + `reports/revenue_analysis_report.md`
- `dashboard/app.py` -> 4-page interactive Streamlit application

## Slide 3: Week 1 — Critical Data Quality Discoveries
1. **Annual Price-Unit Mismatch:** `raw/subscriptions.csv` stored monthly rates (`$29/$79/$149`) for all 33 annual subscriptions, whereas `payments.csv` collected `12x` (`$348/$948/$1,788`). Standardizing `recurring_price` in `subscriptions_clean.csv` prevented a 12x undercount of annual MRR.
2. **Lifecycle Event Integrity:** Only `20` of `35` events in `subscription_events.csv` occur in `2024–2025` on active subscriptions (`12` are dated in `2026`, and `4` occur post-cancellation). Furthermore, `payments.csv` was never adjusted after plan changes.
3. **Floating-Point Rounding:** Cleaned `23.200000000000003` style artifacts across prices and payments.

## Slide 4: Week 2 — Revenue Growth & Subscription Lifecycle
- **MRR Growth:** Grew from **\$461.40** (`2024-01`, 6 customers) to a peak of **\$10,332.70** (`2025-11`, 155 active) and ended at **\$10,280.50** (`2025-12`, **\$123,366.00 ARR**, 153 active customers, ARPU **\$67.19**).
- **Lifecycle Totals:** `180` new subscriptions, `27` cancellations, `17` valid in-window upgrades (`+$1,023.00` event-implied Expansion MRR), and `3` valid in-window downgrades (`-$182.00` event-implied Contraction MRR).
- **December 2025 Dip:** Explained cleanly by `0` new signups in `2025-12` (`max(start_date) = 2025-11-29`) and `2` cancellations.

## Slide 5: Week 3 — Customer Retention & Churn
- **Churn Rates:** Average monthly customer churn (months 2–24) = **1.51%**; average gross revenue churn = **1.31%**. Peak churn occurred in June–July 2025 (`5` cancellations each).
- **Cohort Retention:** Overall retention tracks at **96.47%** (Month 3), **91.43%** (Month 6), and **79.12%** (Month 12) (see `reports/figures/cohort_retention.png` and `retention_by_plan.png`).
- **Caveat:** Small cohort sizes (`3–17` customers/cohort) mean individual cancellations create visible step changes.

## Slide 6: Week 3 — Growth Efficiency, Forecasting & Honest Limitations
- **Baseline MRR Forecast:** 24 monthly observations support an OLS linear trend (`+$460.98/month`, $R^2 = 0.9917$, 6-month holdout MAE = `\$221.80`, MAPE = `2.29%`) projecting 6 months ahead with 95% intervals — with explicit caveat around `2025-12` zero-acquisition tail.
- **Why CAC & LTV Are Withheld:** `marketing_spend.csv` logs only `24` of `96` `(month, channel)` pairs (1 channel/month), assigns `\$34,725` to `Organic`, and lacks campaign attribution & gross margin data.

## Slide 7: Week 4 — Interactive Streamlit & Power BI Dashboards
- Show live walkthrough of all 4 Streamlit pages + Sidebar filters (Date Range, Plan, Segment, Acquisition Channel) and the equivalent Power BI model (`subscription_monthly_snapshots.csv`).

## Slide 8: Business & Engineering Recommendations
1. Enforce billing-unit validation and real-time event-to-billing sync at ingestion.
2. Collect complete channel-level paid spend, attribution keys, and gross margin before computing LTV:CAC.
3. Investigate June–July 2025 churn spike and monitor month 3–6 onboarding retention.
