"""Week 2 & Week 3: Core SaaS KPI, lifecycle movement, snapshot, and cohort logic.

All MRR calculations normalize annual subscriptions by dividing the billed
annual price by 12. When using ``data/interim/subscriptions_clean.csv``, annual
prices have already been standardized against ``payments.csv`` in Week 1.
"""

from typing import Optional
import pandas as pd

PLAN_LIST_PRICE_USD = {
    "Basic": 29.0,
    "Pro": 79.0,
    "Business": 149.0,
}


def compute_normalized_mrr(df: pd.DataFrame) -> pd.Series:
    """Return monthly normalized MRR for each subscription row."""
    return df.apply(
        lambda r: round(float(r.recurring_price) / 12.0, 2)
        if str(r.billing_interval).strip().lower() == "annual"
        else round(float(r.recurring_price), 2),
        axis=1,
    )


def _active_at_month_end(subs: pd.DataFrame, month_end: pd.Timestamp) -> pd.DataFrame:
    """Return subscriptions active at ``month_end`` with normalized ``mrr``."""
    active = subs[
        (subs["start_date"] <= month_end)
        & (subs["end_date"].isna() | (subs["end_date"] > month_end))
    ].copy()
    active["mrr"] = compute_normalized_mrr(active)
    return active


def build_lifecycle_events_enriched(
    events: pd.DataFrame,
    subs: pd.DataFrame,
    customers: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Enrich lifecycle events with subscription discount, dimensions, and implied MRR delta.

    Note: In the raw synthetic dataset, ``subscription_events.csv`` logs
    upgrades/downgrades without updating ``subscriptions.csv`` or
    ``payments.csv``. We compute the implied monthly MRR delta using plan list
    prices adjusted by each subscription's ``discount_rate``.
    """
    if events is None or events.empty:
        return pd.DataFrame(
            columns=[
                "event_id",
                "subscription_id",
                "customer_id",
                "event_type",
                "event_date",
                "month",
                "old_plan",
                "new_plan",
                "discount_rate",
                "billing_interval",
                "implied_mrr_delta",
                "expansion_mrr",
                "contraction_mrr",
                "is_valid_in_window",
                "validation_note",
            ]
        )

    sub_cols = ["subscription_id", "discount_rate", "billing_interval", "plan"]
    merged = events.merge(subs[sub_cols], on="subscription_id", how="left")
    if customers is not None and not customers.empty:
        merged = merged.merge(
            customers[["customer_id", "segment", "acquisition_channel"]],
            on="customer_id",
            how="left",
        )

    merged["discount_rate"] = merged["discount_rate"].fillna(0.0)
    merged["month"] = pd.to_datetime(merged["event_date"]).dt.strftime("%Y-%m")

    def _delta(row) -> float:
        old_p = PLAN_LIST_PRICE_USD.get(row.old_plan, 0.0)
        new_p = PLAN_LIST_PRICE_USD.get(row.new_plan, 0.0)
        return round((new_p - old_p) * (1.0 - float(row.discount_rate)), 2)

    merged["implied_mrr_delta"] = [_delta(r) for r in merged.itertuples()]
    if "is_valid_in_window" not in merged.columns:
        merged["is_valid_in_window"] = True
        merged["validation_note"] = "valid"

    valid_mask = merged["is_valid_in_window"].fillna(False)
    merged["expansion_mrr"] = merged.apply(
        lambda r: r["implied_mrr_delta"]
        if (bool(r["is_valid_in_window"]) and r["implied_mrr_delta"] > 0)
        else 0.0,
        axis=1,
    )
    merged["contraction_mrr"] = merged.apply(
        lambda r: abs(r["implied_mrr_delta"])
        if (bool(r["is_valid_in_window"]) and r["implied_mrr_delta"] < 0)
        else 0.0,
        axis=1,
    )
    return merged


def build_monthly_kpis(
    subs: pd.DataFrame,
    events: Optional[pd.DataFrame] = None,
    end_month: str = "2025-12-01",
) -> pd.DataFrame:
    """Build monthly SaaS KPIs including MRR, movements, churn, and NRR.

    Parameters
    ----------
    subs:
        Cleaned subscriptions DataFrame.
    events:
        Optional lifecycle events DataFrame (used for upgrade/downgrade
        counts and event-implied expansion/contraction MRR).
    end_month:
        Last month-start timestamp to include in the reporting range.
    """
    first = subs["start_date"].min().to_period("M").to_timestamp()
    last = max(pd.Timestamp(end_month), subs["start_date"].max().to_period("M").to_timestamp())
    months = pd.date_range(first, last, freq="MS")

    enriched_events = (
        build_lifecycle_events_enriched(events, subs)
        if events is not None and not events.empty
        else pd.DataFrame()
    )
    valid_events = (
        enriched_events[enriched_events["is_valid_in_window"]].copy()
        if not enriched_events.empty
        else pd.DataFrame()
    )

    records = []
    prev_customers: set = set()
    prev_mrr = 0.0

    for month in months:
        month_str = month.strftime("%Y-%m")
        end = month + pd.offsets.MonthEnd(0)

        active = _active_at_month_end(subs, end)
        customers = set(active["customer_id"])
        mrr = float(active["mrr"].sum()) if len(active) else 0.0

        new = subs[(subs["start_date"] >= month) & (subs["start_date"] <= end)].copy()
        new_mrr = float(compute_normalized_mrr(new).sum()) if len(new) else 0.0

        cancelled = subs[
            subs["end_date"].notna()
            & (subs["end_date"] >= month)
            & (subs["end_date"] <= end)
        ].copy()
        lost_customers = set(cancelled["customer_id"]) & prev_customers
        lost_mrr = float(compute_normalized_mrr(cancelled).sum()) if len(cancelled) else 0.0

        if not valid_events.empty:
            m_ev = valid_events[valid_events["month"] == month_str]
            upgrades = int((m_ev["event_type"] == "upgrade").sum())
            downgrades = int((m_ev["event_type"] == "downgrade").sum())
            expansion_mrr = float(m_ev["expansion_mrr"].sum())
            contraction_mrr = float(m_ev["contraction_mrr"].sum())
        else:
            upgrades = 0
            downgrades = 0
            expansion_mrr = 0.0
            contraction_mrr = 0.0

        cust_churn_pct = (
            round(len(lost_customers) / len(prev_customers) * 100.0, 2)
            if prev_customers
            else 0.0
        )
        gross_rev_churn_pct = (
            round(lost_mrr / prev_mrr * 100.0, 2) if prev_mrr > 0 else 0.0
        )
        net_rev_churn_pct = (
            round((lost_mrr + contraction_mrr - expansion_mrr) / prev_mrr * 100.0, 2)
            if prev_mrr > 0
            else 0.0
        )
        nrr_pct = (
            round(
                (prev_mrr + expansion_mrr - contraction_mrr - lost_mrr)
                / prev_mrr
                * 100.0,
                2,
            )
            if prev_mrr > 0
            else 100.0
        )

        active_cust_count = int(len(customers))
        arpu = round(mrr / active_cust_count, 2) if active_cust_count else 0.0

        records.append(
            {
                "month": month_str,
                "mrr": round(mrr, 2),
                "arr": round(mrr * 12.0, 2),
                "active_subscriptions": int(len(active)),
                "active_customers": active_cust_count,
                "arpu": arpu,
                "new_subscriptions": int(len(new)),
                "cancellations": int(len(cancelled)),
                "upgrades": upgrades,
                "downgrades": downgrades,
                "new_mrr": round(new_mrr, 2),
                "expansion_mrr": round(expansion_mrr, 2),
                "contraction_mrr": round(contraction_mrr, 2),
                "churned_mrr": round(lost_mrr, 2),
                "net_new_contracted_mrr": round(new_mrr - lost_mrr, 2),
                "net_new_with_events_mrr": round(
                    new_mrr + expansion_mrr - contraction_mrr - lost_mrr, 2
                ),
                "customer_churn_rate_pct": cust_churn_pct,
                "gross_revenue_churn_rate_pct": gross_rev_churn_pct,
                "net_revenue_churn_rate_pct": net_rev_churn_pct,
                "revenue_churn_rate_pct": gross_rev_churn_pct,
                "nrr_pct": nrr_pct,
            }
        )

        prev_customers = customers
        prev_mrr = mrr

    return pd.DataFrame(records)


def build_monthly_subscription_snapshots(
    subs: pd.DataFrame,
    customers: pd.DataFrame,
    end_month: str = "2025-12-01",
) -> pd.DataFrame:
    """Create a month-by-subscription grain table for Power BI and Streamlit filtering.

    Includes both subscriptions active at month-end and subscriptions cancelled
    during the month, enabling dynamic filtering by plan, segment, and channel.
    """
    enriched = subs.merge(
        customers[["customer_id", "segment", "acquisition_channel"]],
        on="customer_id",
        how="left",
    ).copy()
    enriched["normalized_mrr"] = compute_normalized_mrr(enriched)

    first = enriched["start_date"].min().to_period("M").to_timestamp()
    last = max(
        pd.Timestamp(end_month),
        enriched["start_date"].max().to_period("M").to_timestamp(),
    )
    months = pd.date_range(first, last, freq="MS")

    frames = []
    for month in months:
        end = month + pd.offsets.MonthEnd(0)
        active_mask = (enriched["start_date"] <= end) & (
            enriched["end_date"].isna() | (enriched["end_date"] > end)
        )
        cancelled_mask = (
            enriched["end_date"].notna()
            & (enriched["end_date"] >= month)
            & (enriched["end_date"] <= end)
        )
        sub_month = enriched[active_mask | cancelled_mask].copy()
        if sub_month.empty:
            continue

        sub_month["month"] = month.strftime("%Y-%m")
        sub_month["is_active_month_end"] = active_mask[active_mask | cancelled_mask].values
        sub_month["is_new_in_month"] = (
            (sub_month["start_date"] >= month) & (sub_month["start_date"] <= end)
        )
        sub_month["is_cancelled_in_month"] = cancelled_mask[
            active_mask | cancelled_mask
        ].values
        sub_month["active_mrr"] = sub_month.apply(
            lambda r: r["normalized_mrr"] if r["is_active_month_end"] else 0.0, axis=1
        )
        sub_month["new_mrr"] = sub_month.apply(
            lambda r: r["normalized_mrr"] if r["is_new_in_month"] else 0.0, axis=1
        )
        sub_month["churned_mrr"] = sub_month.apply(
            lambda r: r["normalized_mrr"] if r["is_cancelled_in_month"] else 0.0, axis=1
        )
        frames.append(
            sub_month[
                [
                    "month",
                    "subscription_id",
                    "customer_id",
                    "plan",
                    "billing_interval",
                    "segment",
                    "acquisition_channel",
                    "normalized_mrr",
                    "active_mrr",
                    "new_mrr",
                    "churned_mrr",
                    "is_active_month_end",
                    "is_new_in_month",
                    "is_cancelled_in_month",
                ]
            ]
        )

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def build_cohort_retention(
    subs: pd.DataFrame, max_month_str: str = "2025-12"
) -> pd.DataFrame:
    """Compute monthly customer cohort retention percentages."""
    x = subs.copy()
    x["cohort_month"] = (
        x.groupby("customer_id")["start_date"]
        .transform("min")
        .dt.to_period("M")
        .astype(str)
    )
    x["start_month"] = x["start_date"].dt.to_period("M")
    x["end_month"] = x["end_date"].dt.to_period("M")
    max_month = pd.Period(max_month_str, "M")

    rows = []
    for cohort, group in x.groupby("cohort_month"):
        cohort_period = pd.Period(cohort, "M")
        customers = set(group["customer_id"])
        for p in pd.period_range(cohort_period, max_month, freq="M"):
            active = {
                r.customer_id
                for r in group.itertuples()
                if r.start_month <= p and (pd.isna(r.end_month) or r.end_month > p)
            }
            age = p.ordinal - cohort_period.ordinal
            rows.append(
                {
                    "cohort_month": cohort,
                    "months_since_start": int(age),
                    "active_customers": int(len(active)),
                    "cohort_size": int(len(customers)),
                    "retention_pct": round(len(active) / len(customers) * 100.0, 2)
                    if customers
                    else 0.0,
                }
            )
    return pd.DataFrame(rows)


def build_cohort_retention_by_plan(
    subs: pd.DataFrame, max_month_str: str = "2025-12"
) -> pd.DataFrame:
    """Compare customer retention curves by initial subscription plan and age."""
    rows = []
    for plan, plan_subs in subs.groupby("plan"):
        plan_cohorts = build_cohort_retention(plan_subs, max_month_str=max_month_str)
        if plan_cohorts.empty:
            continue
        agg = (
            plan_cohorts.groupby("months_since_start", as_index=False)
            .agg(
                active_customers=("active_customers", "sum"),
                eligible_customers=("cohort_size", "sum"),
            )
        )
        agg["plan"] = plan
        agg["retention_pct"] = (
            agg["active_customers"] / agg["eligible_customers"] * 100.0
        ).round(2)
        rows.append(agg)

    if not rows:
        return pd.DataFrame(
            columns=[
                "plan",
                "months_since_start",
                "active_customers",
                "eligible_customers",
                "retention_pct",
            ]
        )
    out = pd.concat(rows, ignore_index=True)
    return out[
        [
            "plan",
            "months_since_start",
            "active_customers",
            "eligible_customers",
            "retention_pct",
        ]
    ]
