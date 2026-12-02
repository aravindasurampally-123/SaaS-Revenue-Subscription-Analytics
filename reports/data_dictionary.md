# Data Dictionary

> **Note:** All datasets under `data/raw/` contain **synthetic demonstration records** generated for educational analytics. Raw files remain immutable; cleaned outputs are exported to `data/interim/` and `data/processed/`.

## 1. Raw & Interim Source Tables

| Table | Field | Type | Description / Business Rule |
|---|---|---|---|
| `customers.csv` | `customer_id` | string | Unique customer identifier (`C0001`–`C0180`) |
| `customers.csv` | `signup_date` | date | Customer signup date (`2024-01-06` to `2025-11-29`) |
| `customers.csv` | `acquisition_channel` | string | `Organic`, `Paid Search`, `Referral`, or `Social` |
| `customers.csv` | `segment` | string | `Startup`, `SMB`, or `Mid-Market` |
| `subscriptions.csv` | `subscription_id` | string | Unique subscription identifier (`S00001`–`S00180`) |
| `subscriptions.csv` | `customer_id` | string | Foreign key to `customers.customer_id` |
| `subscriptions.csv` | `plan` | string | `Basic` (\$29/mo list), `Pro` (\$79/mo list), `Business` (\$149/mo list) |
| `subscriptions.csv` | `start_date` | date | Subscription start date |
| `subscriptions.csv` | `end_date` | date | Cancellation date; blank (`NULL`) means active |
| `subscriptions.csv` | `status` | string | `active` or `cancelled` |
| `subscriptions.csv` | `billing_interval` | string | `monthly` or `annual` |
| `subscriptions.csv` | `recurring_price` | float | **Raw:** monthly rate even on annual rows. **Interim (`subscriptions_clean.csv`):** standardized to full billing-interval price (`12x` for annual verified against `payments.csv`) |
| `subscriptions.csv` | `discount_rate` | float | Applied discount fraction (`0.0`, `0.1`, `0.2`) |
| `subscriptions.csv` | `currency` | string | ISO 4217 currency code (`USD`) |
| `subscriptions_clean.csv` | `normalized_mrr` | float | Standardized Monthly Recurring Revenue (`recurring_price / 12` for annual) |
| `subscriptions_clean.csv` | `price_unit_standardized` | bool | `True` if annual price was scaled by 12 to reconcile with `payments.csv` |
| `subscription_events.csv` | `event_id` | string | Unique event identifier (`E0001`–`E0035`) |
| `subscription_events.csv` | `event_type` | string | `upgrade` or `downgrade` |
| `subscription_events.csv` | `event_date` | date | Timestamp of plan change |
| `subscription_events.csv` | `old_plan` / `new_plan` | string | Previous and new plan tiers |
| `subscription_events_clean.csv` | `is_valid_in_window` | bool | `True` only when event falls in `2024-01`–`2025-12` and before cancellation `end_date` |
| `payments.csv` | `payment_id` | string | Unique payment transaction ID (`P000001`–`P001748`) |
| `payments.csv` | `amount` | float | Cash collected on `payment_date` (`1x` monthly or `12x` annual); used for billing reconciliation, not directly as MRR |
| `marketing_spend.csv` | `month` / `acquisition_channel` / `marketing_spend` | date / str / float | Partial spend records (only 24 of 96 channel-months populated; not attributable to customer cohorts) |

## 2. Processed Analytics Outputs (`data/processed/`)

| File | Grain | Purpose |
|---|---|---|
| `monthly_kpis.csv` | 1 row per month | Core MRR, ARR, active base, ARPU, New/Expansion/Contraction/Churned MRR, churn rates, NRR |
| `subscription_monthly_snapshots.csv` | 1 row per `(month, subscription_id)` | Enables dynamic filtering by Plan, Segment, Channel, and Date in Power BI & Streamlit |
| `subscription_events_clean.csv` | 1 row per event | Enriched upgrade/downgrade events with validity flags and `implied_mrr_delta` |
| `cohort_retention.csv` | 1 row per `(cohort_month, months_since_start)` | Monthly customer cohort sizes and retention percentages |
| `cohort_retention_by_plan.csv` | 1 row per `(plan, months_since_start)` | Retention comparison curves across `Basic`, `Pro`, and `Business` |
| `mrr_forecast.csv` | 1 row per month (`actual` + 6m `forecast`) | Baseline OLS linear trend projection with 95% prediction intervals |
| `forecast_diagnostics.csv` | 1 summary row | Slope, $R^2$, holdout MAE, holdout MAPE, and caveats |
| `cac_ltv_audit.json` | JSON summary | Automated data-availability audit explaining why CAC and LTV are withheld |
