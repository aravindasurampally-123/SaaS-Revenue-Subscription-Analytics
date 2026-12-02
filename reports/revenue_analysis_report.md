# SaaS Revenue & Subscription Analytics — Final Analytical Report

> **Synthetic Data Disclosure:** All source files in `data/raw/` contain **synthetic demonstration data** generated for educational analytics modeling. Do not present these metrics as actual company performance.

## 1. Executive Summary

- **Reporting Window:** `2024-01` through `2025-12` (24 months)
- **Starting MRR (`2024-01`):** **\$461.40** (6 active customers)
- **Ending MRR (`2025-12`):** **\$10,280.50** (ARR: **\$123,366.00**, 153 active customers, ARPU: **\$67.19**)
- **Peak MRR:** **\$10,332.70** in `2025-11`
- **Subscription Lifecycle Totals (24 Months):** **180** new subscriptions, **27** cancellations, **17** valid in-window upgrades (**+\$1,023.00** event-implied Expansion MRR), **3** valid in-window downgrades (**-\$182.00** event-implied Contraction MRR).
- **Average Monthly Churn (excluding month 1):** Customer churn = **1.51%**, Gross revenue churn = **1.31%**.

## 2. Revenue & Plan Mix Analysis

| Plan | Active Subs | MRR | Share of MRR |
|---|---:|---:|---:|
| Basic | 66 | $1,812.50 | 17.6% |
| Business | 29 | $4,067.70 | 39.6% |
| Pro | 58 | $4,400.30 | 42.8% |

- Annual subscriptions (`33` out of `180`) were standardized in `data/interim/subscriptions_clean.csv` after verifying against `payments.csv` that raw `recurring_price` values stored monthly rates instead of 12x annual totals.
- Peak cancellations occurred in `2025-06` and `2025-07` (`5` cancellations each), while `2025-12` recorded `0` new signups (`max(start_date) = 2025-11-29`) and `2` cancellations, causing MRR to dip slightly from `\$10,332.70` (`2025-11`) to `\$10,280.50` (`2025-12`).

## 3. Cohort Retention & Plan Comparison

- **Overall Cohort Retention:** Month-3 = **96.47%**, Month-6 = **91.43%**, Month-12 = **79.12%**.
- **Basic**: Month-6 retention = **91.67%**, Month-12 retention = **78.57%**
- **Business**: Month-6 retention = **95.65%**, Month-12 retention = **100.00%**
- **Pro**: Month-6 retention = **89.47%**, Month-12 retention = **73.68%**
- **Sample-size caveat:** Individual monthly cohorts contain between 3 and 17 customers; single cancellations in smaller cohorts cause noticeable percentage swings.

## 4. Growth Efficiency, Forecasting & Data Limitations

### Revenue Forecasting
- **Method:** Baseline Ordinary Least Squares (OLS) linear trend fitted across **24** monthly observations.
- **Trend slope:** **+\$460.98/month** ($R^2 = 0.9917$).
- **Out-of-sample backtest (6-month holdout):** MAE = **\$221.80**, MAPE = **2.29%**.
- **Caveat:** Baseline OLS linear trend on 24 synthetic months. Note that 2025-12 had 0 new signups, so future actuals depend on whether customer acquisition resumes at historical pace.

### CAC & LTV Assessment
- **CAC & LTV Status:** Intentionally **not calculated** as definitive KPIs.
- **Observed Gaps:**
  - marketing_spend.csv records only 24 of 96 expected (month, channel) pairs (1 channel per month), whereas customers.csv records signups across all 4 channels every month.
  - Organic channel contains $34,725 of unattributed spend without campaign IDs or attribution windows.
  - No direct spend-to-cohort attribution key exists between marketing_spend.csv and acquired customers.
  - Gross margin percentage and cost-to-serve (COGS) are not provided in any source dataset.
  - Subscription lifecycle upgrades/downgrades in subscription_events.csv are unsynced with billing amounts in payments.csv.

## 5. Recommendations

1. **Reconcile Event & Billing Pipelines:** Sync plan upgrades/downgrades from `subscription_events` into `subscriptions` and `payments` in real time, and validate event timestamps before ingestion to block post-cancellation and future-dated events.
2. **Standardize Pricing Units at Ingestion:** Enforce explicit `billing_interval` price constraints (`annual = 12 * monthly_equivalent` or store a dedicated `monthly_list_price` column) so downstream MRR normalization never undercounts annual contracts.
3. **Unlock Attributable CAC & LTV:** Collect complete `(month, acquisition_channel)` paid spend (removing or separating non-paid Organic overhead), link customers to campaign attribution windows, and add gross margin / COGS data before reporting LTV:CAC ratios.
4. **Target Mid-Year Retention Risks:** Investigate why June–July 2025 experienced elevated cancellations (`10` combined) and monitor onboarding engagement during months 3–6.
