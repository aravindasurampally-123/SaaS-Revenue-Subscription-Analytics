"""Unit tests for Week 2 & Week 3 KPI, movement, churn, and cohort calculations."""

import pandas as pd
from src.kpis import (
    build_monthly_kpis,
    build_cohort_retention,
    build_cohort_retention_by_plan,
    build_lifecycle_events_enriched,
)


def test_annual_price_normalized_to_monthly_mrr():
    data = pd.DataFrame(
        [
            {
                "subscription_id": "S1",
                "customer_id": "C1",
                "plan": "Pro",
                "start_date": pd.Timestamp("2024-01-01"),
                "end_date": pd.NaT,
                "billing_interval": "annual",
                "recurring_price": 1200.0,
            }
        ]
    )
    result = build_monthly_kpis(data)
    assert result.iloc[0]["mrr"] == 100.0
    assert result.iloc[0]["arr"] == 1200.0


def test_mid_month_cancellation_active_boundary_and_churn():
    # Active at 2024-01-31, cancelled on 2024-02-15 -> not active at 2024-02-29
    data = pd.DataFrame(
        [
            {
                "subscription_id": "S1",
                "customer_id": "C1",
                "plan": "Basic",
                "start_date": pd.Timestamp("2024-01-05"),
                "end_date": pd.Timestamp("2024-02-15"),
                "billing_interval": "monthly",
                "recurring_price": 29.0,
                "discount_rate": 0.0,
            },
            {
                "subscription_id": "S2",
                "customer_id": "C2",
                "plan": "Pro",
                "start_date": pd.Timestamp("2024-01-10"),
                "end_date": pd.NaT,
                "billing_interval": "monthly",
                "recurring_price": 79.0,
                "discount_rate": 0.0,
            },
        ]
    )
    result = build_monthly_kpis(data, end_month="2024-03-01")
    jan = result[result["month"] == "2024-01"].iloc[0]
    feb = result[result["month"] == "2024-02"].iloc[0]

    assert jan["mrr"] == 108.0
    assert jan["active_customers"] == 2
    assert feb["mrr"] == 79.0
    assert feb["cancellations"] == 1
    assert feb["churned_mrr"] == 29.0
    assert feb["customer_churn_rate_pct"] == 50.0
    assert feb["gross_revenue_churn_rate_pct"] == round(29.0 / 108.0 * 100.0, 2)


def test_event_implied_expansion_and_contraction_mrr():
    subs = pd.DataFrame(
        [
            {
                "subscription_id": "S1",
                "customer_id": "C1",
                "plan": "Basic",
                "start_date": pd.Timestamp("2024-01-01"),
                "end_date": pd.NaT,
                "billing_interval": "monthly",
                "recurring_price": 26.1,
                "discount_rate": 0.1,
            },
            {
                "subscription_id": "S2",
                "customer_id": "C2",
                "plan": "Business",
                "start_date": pd.Timestamp("2024-01-01"),
                "end_date": pd.NaT,
                "billing_interval": "monthly",
                "recurring_price": 149.0,
                "discount_rate": 0.0,
            },
        ]
    )
    events = pd.DataFrame(
        [
            {
                "event_id": "E1",
                "subscription_id": "S1",
                "customer_id": "C1",
                "event_type": "upgrade",
                "event_date": pd.Timestamp("2024-02-10"),
                "old_plan": "Basic",
                "new_plan": "Pro",
                "is_valid_in_window": True,
                "validation_note": "valid",
            },
            {
                "event_id": "E2",
                "subscription_id": "S2",
                "customer_id": "C2",
                "event_type": "downgrade",
                "event_date": pd.Timestamp("2024-02-15"),
                "old_plan": "Business",
                "new_plan": "Pro",
                "is_valid_in_window": True,
                "validation_note": "valid",
            },
            {
                "event_id": "E3",
                "subscription_id": "S1",
                "customer_id": "C1",
                "event_type": "upgrade",
                "event_date": pd.Timestamp("2026-03-01"),
                "old_plan": "Pro",
                "new_plan": "Business",
                "is_valid_in_window": False,
                "validation_note": "after_reporting_window_2025_12_31",
            },
        ]
    )
    enriched = build_lifecycle_events_enriched(events, subs)
    assert enriched.loc[enriched["event_id"] == "E1", "expansion_mrr"].iloc[0] == 45.0
    assert enriched.loc[enriched["event_id"] == "E2", "contraction_mrr"].iloc[0] == 70.0
    assert enriched.loc[enriched["event_id"] == "E3", "expansion_mrr"].iloc[0] == 0.0

    monthly = build_monthly_kpis(subs, events=events, end_month="2024-02-01")
    feb = monthly[monthly["month"] == "2024-02"].iloc[0]
    assert feb["upgrades"] == 1
    assert feb["downgrades"] == 1
    assert feb["expansion_mrr"] == 45.0
    assert feb["contraction_mrr"] == 70.0


def test_cohort_retention_and_plan_comparison():
    subs = pd.DataFrame(
        [
            {
                "subscription_id": "S1",
                "customer_id": "C1",
                "plan": "Basic",
                "start_date": pd.Timestamp("2024-01-05"),
                "end_date": pd.Timestamp("2024-02-10"),
            },
            {
                "subscription_id": "S2",
                "customer_id": "C2",
                "plan": "Basic",
                "start_date": pd.Timestamp("2024-01-15"),
                "end_date": pd.NaT,
            },
        ]
    )
    coh = build_cohort_retention(subs, max_month_str="2024-03")
    age0 = coh[coh["months_since_start"] == 0].iloc[0]
    age1 = coh[coh["months_since_start"] == 1].iloc[0]
    assert age0["retention_pct"] == 100.0
    assert age1["retention_pct"] == 50.0

    by_plan = build_cohort_retention_by_plan(subs, max_month_str="2024-03")
    assert set(by_plan["plan"]) == {"Basic"}
    assert by_plan.loc[by_plan["months_since_start"] == 1, "retention_pct"].iloc[0] == 50.0
