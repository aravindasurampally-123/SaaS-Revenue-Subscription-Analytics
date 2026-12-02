# Data Quality Audit Report (Week 1)

> **Important Notice:** All raw files in `data/raw/` are **synthetic demonstration records**. Raw files are preserved unchanged; all standardized tables are written to `data/interim/`.

## 1. Source Inventory & Completeness

| Table | Rows | Cols | Duplicate Rows | Duplicate IDs | Null Cells | Date Range |
|---|---:|---:|---:|---:|---:|---|
| customers.csv | 180 | 4 | 0 | 0 | 0 | 2024-01-06 to 2025-11-29 |
| subscriptions.csv | 180 | 10 | 0 | 0 | 153 | 2024-01-06 to 2025-11-29 |
| subscription_events.csv | 35 | 7 | 0 | 0 | 0 | 2024-06-23 to 2026-09-21 |
| payments.csv | 1,748 | 7 | 0 | 0 | 0 | 2024-01-01 to 2025-12-01 |
| marketing_spend.csv | 24 | 3 | 0 | 0 | 0 | 2024-01-01 to 2025-12-01 |

- **Null values note:** `subscriptions.csv` contains 153 null `end_date` values, which is expected because all 153 `active` subscriptions have blank end dates (`status == 'active'`). Zero unexpected nulls exist across primary keys, prices, currencies, or dates.
- **Duplicates:** `0` duplicate rows and `0` duplicate primary keys across all five tables.
- **Referential integrity:** `0` orphan customer IDs in `subscriptions.csv` and `0` orphan subscription IDs in `payments.csv`.

## 2. Schema, Date, Status, Price & Currency Checks

| Check | Result | Action Taken |
|---|---|---|
| Non-positive `recurring_price` | 0 | Filtered if `<= 0` (none found) |
| Unsupported currency (non-USD) | 0 | Validated all rows are `USD` |
| Invalid subscription status | 0 | Verified only `active` / `cancelled` |
| Status vs `end_date` mismatch | 0 | Verified `active` -> blank, `cancelled` -> non-blank |
| `start_date > end_date` | 0 | Verified chronological validity |
| Floating-point rounding artifacts | 30 subs / 341 payments | Rounded prices/amounts (e.g., `23.200000000000003` -> `23.20`) |

## 3. Critical Cross-Table Findings & Cleaning Decisions

### A. Annual `recurring_price` Unit Mismatch (Fixed in Interim Layer)
- **Finding:** Cross-checking `subscriptions.csv` against `payments.csv` revealed that all **33 annual subscriptions** store the *monthly* rate (`$23.20`–`$149.00`) in `raw/subscriptions.csv`, whereas `payments.csv` actually charges `12x` that amount annually (`$278.40`–`$1,788.00`).
- **Why this matters:** Naively applying `recurring_price / 12` to raw annual rows would undercount annual MRR by 12x (e.g., turning a `$149/mo` Business plan into `$12.42/mo`).
- **Resolution:** In `data/interim/subscriptions_clean.csv`, `source_recurring_price` preserves the original value, `recurring_price` is standardized to the billing-interval total (`source_recurring_price * 12` for verified annual subscriptions), `price_unit_standardized` flags modified rows, and `normalized_mrr` records the verified monthly equivalent.

### B. Lifecycle Events Out-of-Window & Unsynced Billing
- **Finding:** Out of **35** rows in `subscription_events.csv`:
  - **12** events have `event_date` in **2026** (outside the `2024-01` to `2025-12` reporting window).
  - **4** events occur *after* the subscription's cancellation `end_date`.
  - **20** events are valid within `2024-01`–`2025-12` on active subscriptions.
  - Across all subscriptions in `payments.csv`, **0** subscriptions changed payment amounts over time, meaning upgrades/downgrades were logged as events without updating `subscriptions.csv` or `payments.csv`.
- **Resolution:** All 35 events are preserved in `subscription_events_clean.csv` with `is_valid_in_window` and `validation_note` flags. Downstream Expansion/Contraction MRR uses only the `20` valid in-window events and is explicitly labeled as **event-implied movement** separate from contracted baseline MRR.

### C. Marketing Spend Attribution Gap (Blocks CAC / LTV)
- **Finding:** `marketing_spend.csv` contains only **24** `(month, acquisition_channel)` rows out of **96** expected combinations (1 channel per month rotating across 4 channels), while `customers.csv` shows signups across all 4 channels every month. Furthermore, `Organic` is assigned **\$34,725** of spend without campaign attribution, and gross margin data is absent.
- **Resolution:** Do **not** fabricate CAC or LTV metrics; report the exact coverage gap in Week 3 & Week 4 outputs.
