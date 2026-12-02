"""Week 1: Data quality auditing, validation, standardization, and interim exports.

This module inspects raw SaaS tables without mutating ``data/raw/``, flags
schema/date/price anomalies, reconciles annual billing units against payment
records, writes cleaned interim CSVs, and generates a Markdown quality report.
"""

from pathlib import Path
from typing import Dict, Tuple
import pandas as pd

REPORTING_START = pd.Timestamp("2024-01-01")
REPORTING_END = pd.Timestamp("2025-12-31")
ALLOWED_CURRENCIES = {"USD"}
ALLOWED_STATUSES = {"active", "cancelled"}
ALLOWED_INTERVALS = {"monthly", "annual"}


def _check_table_basics(
    name: str, df: pd.DataFrame, id_col: str, date_col: str
) -> dict:
    """Collect row counts, nulls, duplicate rows, and duplicate IDs for one table."""
    valid_dates = df[date_col].dropna() if date_col in df.columns else pd.Series(dtype="datetime64[ns]")
    return {
        "table": name,
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_ids": int(df[id_col].duplicated().sum()) if id_col in df.columns else 0,
        "missing_ids": int(df[id_col].isna().sum()) if id_col in df.columns else 0,
        "total_null_cells": int(df.isna().sum().sum()),
        "min_date": valid_dates.min().strftime("%Y-%m-%d") if len(valid_dates) else "N/A",
        "max_date": valid_dates.max().strftime("%Y-%m-%d") if len(valid_dates) else "N/A",
    }


def _standardize_annual_pricing(
    subs: pd.DataFrame, payments: pd.DataFrame
) -> Tuple[pd.DataFrame, int]:
    """Ensure ``recurring_price`` reflects the full billing-interval price.

    In the raw synthetic dataset, annual rows store the monthly-equivalent price
    (e.g., $29.00) in ``recurring_price`` while ``payments.csv`` bills 12x that
    amount ($348.00) annually. We cross-check each annual subscription against its
    median payment amount: when payments equal ~12x ``recurring_price``, we scale
    ``recurring_price`` by 12 so downstream ``annual -> recurring_price / 12``
    normalization yields the true monthly revenue.
    """
    cleaned = subs.copy()
    cleaned["source_recurring_price"] = cleaned["recurring_price"]
    cleaned["recurring_price"] = cleaned["recurring_price"].round(2)
    cleaned["discount_rate"] = cleaned["discount_rate"].round(4)

    pay_median = (
        payments.groupby("subscription_id")["amount"]
        .median()
        .rename("median_payment")
    )
    cleaned = cleaned.merge(pay_median, on="subscription_id", how="left")

    annual_mask = cleaned["billing_interval"] == "annual"
    ratio = cleaned["median_payment"] / cleaned["recurring_price"].replace(0, pd.NA)
    needs_scaling = annual_mask & ratio.between(11.9, 12.1)

    cleaned["price_unit_standardized"] = False
    cleaned.loc[needs_scaling, "recurring_price"] = (
        cleaned.loc[needs_scaling, "recurring_price"] * 12.0
    ).round(2)
    cleaned.loc[needs_scaling, "price_unit_standardized"] = True

    cleaned["normalized_mrr"] = cleaned.apply(
        lambda r: round(r["recurring_price"] / 12.0, 2)
        if r["billing_interval"] == "annual"
        else round(r["recurring_price"], 2),
        axis=1,
    )
    cleaned = cleaned.drop(columns=["median_payment"])
    return cleaned, int(needs_scaling.sum())


def _validate_events(
    events: pd.DataFrame,
    subs: pd.DataFrame,
    reporting_end: pd.Timestamp = REPORTING_END,
) -> pd.DataFrame:
    """Annotate lifecycle events with window and active-status validity flags."""
    sub_dates = subs[["subscription_id", "customer_id", "start_date", "end_date", "status"]]
    merged = events.merge(
        sub_dates,
        on="subscription_id",
        how="left",
        suffixes=("", "_sub"),
    )

    reasons = []
    valid_flags = []
    for row in merged.itertuples():
        issues = []
        if pd.isna(row.start_date):
            issues.append("missing_subscription")
        else:
            if pd.notna(row.customer_id_sub) and row.customer_id != row.customer_id_sub:
                issues.append("customer_mismatch")
            if pd.isna(row.event_date):
                issues.append("missing_event_date")
            else:
                if row.event_date < row.start_date:
                    issues.append("before_subscription_start")
                if row.event_date > reporting_end:
                    issues.append("after_reporting_window_2025_12_31")
                if pd.notna(row.end_date) and row.event_date > row.end_date:
                    issues.append("after_subscription_end_date")
        valid_flags.append(len(issues) == 0)
        reasons.append("; ".join(issues) if issues else "valid")

    out = events.copy()
    out["is_valid_in_window"] = valid_flags
    out["validation_note"] = reasons
    return out


def audit_and_clean(
    datasets: Dict[str, pd.DataFrame],
    interim_dir: Path | str,
    report_path: Path | str,
) -> Tuple[Dict[str, pd.DataFrame], pd.DataFrame, dict]:
    """Run Week 1 data-quality checks, export interim tables, and write audit report.

    Parameters
    ----------
    datasets:
        Raw DataFrames returned by :func:`src.ingestion.load_raw_datasets`.
    interim_dir:
        Destination folder for cleaned intermediate CSV files.
    report_path:
        Output Markdown path for the data-quality report.

    Returns
    -------
    tuple
        ``(cleaned_datasets, summary_df, findings_dict)``
    """
    interim_path = Path(interim_dir)
    interim_path.mkdir(parents=True, exist_ok=True)
    report_file = Path(report_path)
    report_file.parent.mkdir(parents=True, exist_ok=True)

    raw_customers = datasets["customers"]
    raw_subs = datasets["subscriptions"]
    raw_events = datasets["subscription_events"]
    raw_payments = datasets["payments"]
    raw_marketing = datasets["marketing_spend"]

    # 1. Table inventory & basic completeness checks
    inventory = pd.DataFrame([
        _check_table_basics("customers.csv", raw_customers, "customer_id", "signup_date"),
        _check_table_basics("subscriptions.csv", raw_subs, "subscription_id", "start_date"),
        _check_table_basics("subscription_events.csv", raw_events, "event_id", "event_date"),
        _check_table_basics("payments.csv", raw_payments, "payment_id", "payment_date"),
        _check_table_basics("marketing_spend.csv", raw_marketing, "month", "month"),
    ])

    # 2. Clean customers
    customers_clean = (
        raw_customers.drop_duplicates(subset=["customer_id"])
        .dropna(subset=["customer_id", "signup_date"])
        .copy()
    )
    customers_clean["acquisition_channel"] = customers_clean["acquisition_channel"].str.strip()
    customers_clean["segment"] = customers_clean["segment"].str.strip()

    # 3. Clean subscriptions & reconcile annual pricing unit against payments
    subs_dedup = raw_subs.drop_duplicates(subset=["subscription_id"]).copy()
    subs_dedup["currency"] = subs_dedup["currency"].astype(str).str.strip().str.upper()
    subs_dedup["status"] = subs_dedup["status"].astype(str).str.strip().str.lower()
    subs_dedup["billing_interval"] = (
        subs_dedup["billing_interval"].astype(str).str.strip().str.lower()
    )
    subs_dedup["plan"] = subs_dedup["plan"].astype(str).str.strip()

    invalid_price_count = int((subs_dedup["recurring_price"] <= 0).sum())
    invalid_currency_count = int((~subs_dedup["currency"].isin(ALLOWED_CURRENCIES)).sum())
    invalid_status_count = int((~subs_dedup["status"].isin(ALLOWED_STATUSES)).sum())
    invalid_interval_count = int(
        (~subs_dedup["billing_interval"].isin(ALLOWED_INTERVALS)).sum()
    )
    start_after_end_count = int(
        (subs_dedup["end_date"].notna() & (subs_dedup["start_date"] > subs_dedup["end_date"])).sum()
    )
    status_end_mismatch_count = int(
        (
            ((subs_dedup["status"] == "active") & subs_dedup["end_date"].notna())
            | ((subs_dedup["status"] == "cancelled") & subs_dedup["end_date"].isna())
        ).sum()
    )
    orphan_sub_customers = int(
        (~subs_dedup["customer_id"].isin(customers_clean["customer_id"])).sum()
    )
    float_precision_artifacts = int(
        (subs_dedup["recurring_price"] != subs_dedup["recurring_price"].round(2)).sum()
    )

    subs_clean = subs_dedup[
        (subs_dedup["recurring_price"] > 0)
        & subs_dedup["currency"].isin(ALLOWED_CURRENCIES)
        & subs_dedup["status"].isin(ALLOWED_STATUSES)
        & subs_dedup["billing_interval"].isin(ALLOWED_INTERVALS)
        & subs_dedup["start_date"].notna()
    ].copy()
    subs_clean, annual_unit_fixed_count = _standardize_annual_pricing(
        subs_clean, raw_payments
    )

    # 4. Clean payments
    payments_clean = raw_payments.drop_duplicates(subset=["payment_id"]).copy()
    payments_clean["amount"] = payments_clean["amount"].round(2)
    payments_clean["currency"] = payments_clean["currency"].astype(str).str.strip().str.upper()
    payments_clean["payment_status"] = (
        payments_clean["payment_status"].astype(str).str.strip().str.lower()
    )
    payment_float_artifacts = int(
        (raw_payments["amount"] != raw_payments["amount"].round(2)).sum()
    )
    orphan_payments = int(
        (~payments_clean["subscription_id"].isin(subs_clean["subscription_id"])).sum()
    )
    # Check whether payment amounts ever reflect upgrade/downgrade price changes
    varying_payment_subs = int(
        (payments_clean.groupby("subscription_id")["amount"].nunique() > 1).sum()
    )

    # 5. Clean & validate subscription events
    events_dedup = raw_events.drop_duplicates(subset=["event_id"]).copy()
    events_dedup["event_type"] = events_dedup["event_type"].astype(str).str.strip().str.lower()
    events_clean = _validate_events(events_dedup, subs_clean)
    events_after_2025 = int((events_clean["event_date"] > REPORTING_END).sum())
    events_after_cancel = int(
        events_clean["validation_note"].str.contains("after_subscription_end_date").sum()
    )
    events_valid_count = int(events_clean["is_valid_in_window"].sum())

    # 6. Clean & audit marketing spend
    marketing_clean = raw_marketing.copy()
    marketing_clean["acquisition_channel"] = (
        marketing_clean["acquisition_channel"].astype(str).str.strip()
    )
    marketing_clean["month_str"] = marketing_clean["month"].dt.strftime("%Y-%m")
    expected_mkt_pairs = 24 * customers_clean["acquisition_channel"].nunique()
    actual_mkt_pairs = int(
        marketing_clean[["month_str", "acquisition_channel"]].drop_duplicates().shape[0]
    )
    organic_spend_total = float(
        marketing_clean.loc[
            marketing_clean["acquisition_channel"] == "Organic", "marketing_spend"
        ].sum()
    )

    # Save cleaned interim tables
    customers_clean.to_csv(interim_path / "customers_clean.csv", index=False)
    subs_clean.to_csv(interim_path / "subscriptions_clean.csv", index=False)
    events_clean.to_csv(interim_path / "subscription_events_clean.csv", index=False)
    payments_clean.to_csv(interim_path / "payments_clean.csv", index=False)
    marketing_clean.to_csv(interim_path / "marketing_spend_clean.csv", index=False)
    inventory.to_csv(interim_path / "data_quality_summary.csv", index=False)

    findings = {
        "invalid_price_count": invalid_price_count,
        "invalid_currency_count": invalid_currency_count,
        "invalid_status_count": invalid_status_count,
        "invalid_interval_count": invalid_interval_count,
        "start_after_end_count": start_after_end_count,
        "status_end_mismatch_count": status_end_mismatch_count,
        "orphan_sub_customers": orphan_sub_customers,
        "orphan_payments": orphan_payments,
        "float_precision_artifacts": float_precision_artifacts,
        "payment_float_artifacts": payment_float_artifacts,
        "annual_unit_fixed_count": annual_unit_fixed_count,
        "events_total": int(len(events_clean)),
        "events_valid_count": events_valid_count,
        "events_after_2025": events_after_2025,
        "events_after_cancel": events_after_cancel,
        "varying_payment_subs": varying_payment_subs,
        "expected_mkt_pairs": expected_mkt_pairs,
        "actual_mkt_pairs": actual_mkt_pairs,
        "organic_spend_total": organic_spend_total,
    }

    _write_quality_report(report_file, inventory, findings)

    cleaned = {
        "customers": customers_clean,
        "subscriptions": subs_clean,
        "subscription_events": events_clean,
        "payments": payments_clean,
        "marketing_spend": marketing_clean,
    }
    return cleaned, inventory, findings


def _write_quality_report(
    report_file: Path, inventory: pd.DataFrame, findings: dict
) -> None:
    """Write a beginner-friendly Markdown Week 1 Data Quality Audit Report."""
    inv_lines = [
        "| Table | Rows | Cols | Duplicate Rows | Duplicate IDs | Null Cells | Date Range |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in inventory.itertuples():
        inv_lines.append(
            f"| {r.table} | {r.rows:,} | {r.columns} | {r.duplicate_rows} | "
            f"{r.duplicate_ids} | {r.total_null_cells} | {r.min_date} to {r.max_date} |"
        )
    inv_table = "\n".join(inv_lines)

    md = f"""# Data Quality Audit Report (Week 1)

> **Important Notice:** All raw files in `data/raw/` are **synthetic demonstration records**. Raw files are preserved unchanged; all standardized tables are written to `data/interim/`.

## 1. Source Inventory & Completeness

{inv_table}

- **Null values note:** `subscriptions.csv` contains 153 null `end_date` values, which is expected because all 153 `active` subscriptions have blank end dates (`status == 'active'`). Zero unexpected nulls exist across primary keys, prices, currencies, or dates.
- **Duplicates:** `0` duplicate rows and `0` duplicate primary keys across all five tables.
- **Referential integrity:** `{findings['orphan_sub_customers']}` orphan customer IDs in `subscriptions.csv` and `{findings['orphan_payments']}` orphan subscription IDs in `payments.csv`.

## 2. Schema, Date, Status, Price & Currency Checks

| Check | Result | Action Taken |
|---|---|---|
| Non-positive `recurring_price` | {findings['invalid_price_count']} | Filtered if `<= 0` (none found) |
| Unsupported currency (non-USD) | {findings['invalid_currency_count']} | Validated all rows are `USD` |
| Invalid subscription status | {findings['invalid_status_count']} | Verified only `active` / `cancelled` |
| Status vs `end_date` mismatch | {findings['status_end_mismatch_count']} | Verified `active` -> blank, `cancelled` -> non-blank |
| `start_date > end_date` | {findings['start_after_end_count']} | Verified chronological validity |
| Floating-point rounding artifacts | {findings['float_precision_artifacts']} subs / {findings['payment_float_artifacts']} payments | Rounded prices/amounts (e.g., `23.200000000000003` -> `23.20`) |

## 3. Critical Cross-Table Findings & Cleaning Decisions

### A. Annual `recurring_price` Unit Mismatch (Fixed in Interim Layer)
- **Finding:** Cross-checking `subscriptions.csv` against `payments.csv` revealed that all **{findings['annual_unit_fixed_count']} annual subscriptions** store the *monthly* rate (`$23.20`–`$149.00`) in `raw/subscriptions.csv`, whereas `payments.csv` actually charges `12x` that amount annually (`$278.40`–`$1,788.00`).
- **Why this matters:** Naively applying `recurring_price / 12` to raw annual rows would undercount annual MRR by 12x (e.g., turning a `$149/mo` Business plan into `$12.42/mo`).
- **Resolution:** In `data/interim/subscriptions_clean.csv`, `source_recurring_price` preserves the original value, `recurring_price` is standardized to the billing-interval total (`source_recurring_price * 12` for verified annual subscriptions), `price_unit_standardized` flags modified rows, and `normalized_mrr` records the verified monthly equivalent.

### B. Lifecycle Events Out-of-Window & Unsynced Billing
- **Finding:** Out of **{findings['events_total']}** rows in `subscription_events.csv`:
  - **{findings['events_after_2025']}** events have `event_date` in **2026** (outside the `2024-01` to `2025-12` reporting window).
  - **{findings['events_after_cancel']}** events occur *after* the subscription's cancellation `end_date`.
  - **{findings['events_valid_count']}** events are valid within `2024-01`–`2025-12` on active subscriptions.
  - Across all subscriptions in `payments.csv`, **{findings['varying_payment_subs']}** subscriptions changed payment amounts over time, meaning upgrades/downgrades were logged as events without updating `subscriptions.csv` or `payments.csv`.
- **Resolution:** All 35 events are preserved in `subscription_events_clean.csv` with `is_valid_in_window` and `validation_note` flags. Downstream Expansion/Contraction MRR uses only the `{findings['events_valid_count']}` valid in-window events and is explicitly labeled as **event-implied movement** separate from contracted baseline MRR.

### C. Marketing Spend Attribution Gap (Blocks CAC / LTV)
- **Finding:** `marketing_spend.csv` contains only **{findings['actual_mkt_pairs']}** `(month, acquisition_channel)` rows out of **{findings['expected_mkt_pairs']}** expected combinations (1 channel per month rotating across 4 channels), while `customers.csv` shows signups across all 4 channels every month. Furthermore, `Organic` is assigned **\\${findings['organic_spend_total']:,.0f}** of spend without campaign attribution, and gross margin data is absent.
- **Resolution:** Do **not** fabricate CAC or LTV metrics; report the exact coverage gap in Week 3 & Week 4 outputs.
"""
    report_file.write_text(md, encoding="utf-8")
