"""Unit tests for Week 1 cleaning, annual price reconciliation, and event validation."""

from pathlib import Path
import pandas as pd
from src.cleaning import audit_and_clean


def test_audit_fixes_annual_unit_and_flags_invalid_events(tmp_path: Path):
    customers = pd.DataFrame(
        [
            {
                "customer_id": "C1",
                "signup_date": pd.Timestamp("2024-01-01"),
                "acquisition_channel": "Organic",
                "segment": "SMB",
            }
        ]
    )
    subs = pd.DataFrame(
        [
            {
                "subscription_id": "S1",
                "customer_id": "C1",
                "plan": "Basic",
                "start_date": pd.Timestamp("2024-01-01"),
                "end_date": pd.Timestamp("2025-05-01"),
                "status": "cancelled",
                "billing_interval": "annual",
                "recurring_price": 29.0,
                "discount_rate": 0.0,
                "currency": "USD",
            }
        ]
    )
    payments = pd.DataFrame(
        [
            {
                "payment_id": "P1",
                "subscription_id": "S1",
                "customer_id": "C1",
                "payment_date": pd.Timestamp("2024-01-01"),
                "amount": 348.0,
                "currency": "USD",
                "payment_status": "paid",
            }
        ]
    )
    events = pd.DataFrame(
        [
            {
                "event_id": "E1",
                "subscription_id": "S1",
                "customer_id": "C1",
                "event_type": "upgrade",
                "event_date": pd.Timestamp("2024-06-01"),
                "old_plan": "Basic",
                "new_plan": "Pro",
            },
            {
                "event_id": "E2",
                "subscription_id": "S1",
                "customer_id": "C1",
                "event_type": "upgrade",
                "event_date": pd.Timestamp("2025-09-01"),
                "old_plan": "Pro",
                "new_plan": "Business",
            },
            {
                "event_id": "E3",
                "subscription_id": "S1",
                "customer_id": "C1",
                "event_type": "downgrade",
                "event_date": pd.Timestamp("2026-02-01"),
                "old_plan": "Business",
                "new_plan": "Pro",
            },
        ]
    )
    marketing = pd.DataFrame(
        [
            {
                "month": pd.Timestamp("2024-01-01"),
                "acquisition_channel": "Organic",
                "marketing_spend": 1000,
            }
        ]
    )

    cleaned, _, findings = audit_and_clean(
        {
            "customers": customers,
            "subscriptions": subs,
            "subscription_events": events,
            "payments": payments,
            "marketing_spend": marketing,
        },
        interim_dir=tmp_path / "interim",
        report_path=tmp_path / "quality.md",
    )

    clean_sub = cleaned["subscriptions"].iloc[0]
    assert clean_sub["recurring_price"] == 348.0
    assert clean_sub["normalized_mrr"] == 29.0
    assert bool(clean_sub["price_unit_standardized"]) is True
    assert findings["annual_unit_fixed_count"] == 1

    ev = cleaned["subscription_events"].set_index("event_id")
    assert bool(ev.loc["E1", "is_valid_in_window"]) is True
    assert bool(ev.loc["E2", "is_valid_in_window"]) is False
    assert "after_subscription_end_date" in ev.loc["E2", "validation_note"]
    assert bool(ev.loc["E3", "is_valid_in_window"]) is False
    assert "after_reporting_window_2025_12_31" in ev.loc["E3", "validation_note"]
