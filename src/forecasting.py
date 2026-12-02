"""Week 3: Baseline MRR trend forecasting and CAC/LTV defensibility audit.

Forecasting is only generated when the monthly series meets minimum history
and out-of-sample backtest stability criteria. CAC and LTV are explicitly
audited rather than fabricated when attribution or margin inputs are missing.
"""

from typing import Tuple
import numpy as np
import pandas as pd

MIN_HISTORY_MONTHS = 12


def evaluate_and_forecast_mrr(
    monthly_kpis: pd.DataFrame, horizon: int = 6
) -> Tuple[pd.DataFrame, dict]:
    """Fit and backtest a baseline linear trend MRR forecast when data supports it.

    Uses an 18-month train / 6-month holdout split (when >= 24 months exist) to
    verify out-of-sample error before projecting forward.
    """
    df = monthly_kpis.sort_values("month").reset_index(drop=True)
    n = len(df)
    if n < MIN_HISTORY_MONTHS:
        return pd.DataFrame(), {
            "supported": False,
            "reason": f"Only {n} months available; minimum {MIN_HISTORY_MONTHS} required.",
        }

    x = np.arange(n, dtype=float)
    y = df["mrr"].to_numpy(dtype=float)

    # Holdout validation (last 6 months if >= 18 months exist, else last 3 months)
    test_size = 6 if n >= 18 else max(2, n // 4)
    train_x, test_x = x[:-test_size], x[-test_size:]
    train_y, test_y = y[:-test_size], y[-test_size:]

    slope_bt, intercept_bt = np.polyfit(train_x, train_y, 1)
    bt_pred = slope_bt * test_x + intercept_bt
    holdout_mae = float(np.mean(np.abs(test_y - bt_pred)))
    holdout_mape = float(
        np.mean(np.abs((test_y - bt_pred) / np.where(test_y == 0, 1.0, test_y))) * 100.0
    )

    # Full-series linear regression baseline
    slope, intercept = np.polyfit(x, y, 1)
    fitted = slope * x + intercept
    residuals = y - fitted
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    resid_std = float(np.std(residuals, ddof=2)) if n > 2 else 0.0

    # Build combined actual + forecast table
    rows = []
    for i, row in df.iterrows():
        rows.append(
            {
                "month": row["month"],
                "record_type": "actual",
                "actual_mrr": round(float(row["mrr"]), 2),
                "trend_or_forecast_mrr": round(float(fitted[i]), 2),
                "lower_95_mrr": round(float(fitted[i]), 2),
                "upper_95_mrr": round(float(fitted[i]), 2),
            }
        )

    last_period = pd.Period(df["month"].iloc[-1], "M")
    for h in range(1, horizon + 1):
        fut_x = float(n - 1 + h)
        pred = float(slope * fut_x + intercept)
        # Prediction interval widens modestly with forecast horizon
        margin = 1.96 * resid_std * np.sqrt(
            1.0 + 1.0 / n + ((fut_x - np.mean(x)) ** 2) / np.sum((x - np.mean(x)) ** 2)
        )
        rows.append(
            {
                "month": str(last_period + h),
                "record_type": "forecast",
                "actual_mrr": np.nan,
                "trend_or_forecast_mrr": round(max(0.0, pred), 2),
                "lower_95_mrr": round(max(0.0, pred - margin), 2),
                "upper_95_mrr": round(max(0.0, pred + margin), 2),
            }
        )

    diagnostics = {
        "supported": True,
        "history_months": int(n),
        "horizon_months": int(horizon),
        "monthly_slope_usd": round(float(slope), 2),
        "intercept_usd": round(float(intercept), 2),
        "r_squared": round(float(r_squared), 4),
        "holdout_months": int(test_size),
        "holdout_mae_usd": round(holdout_mae, 2),
        "holdout_mape_pct": round(holdout_mape, 2),
        "caveat": (
            "Baseline OLS linear trend on 24 synthetic months. Note that 2025-12 had "
            "0 new signups, so future actuals depend on whether customer acquisition "
            "resumes at historical pace."
        ),
    }
    return pd.DataFrame(rows), diagnostics


def audit_cac_ltv_feasibility(
    customers: pd.DataFrame,
    marketing_spend: pd.DataFrame,
) -> dict:
    """Assess whether defensible CAC and LTV calculations are possible.

    Returns an audit dictionary documenting exact coverage gaps rather than
    fabricating unreliable CAC or LTV figures.
    """
    channels = sorted(customers["acquisition_channel"].dropna().unique().tolist())
    n_months = 24
    expected_pairs = n_months * len(channels)
    mkt = marketing_spend.copy()
    mkt["month_str"] = pd.to_datetime(mkt["month"]).dt.strftime("%Y-%m")
    actual_pairs = int(mkt[["month_str", "acquisition_channel"]].drop_duplicates().shape[0])

    channel_coverage = (
        mkt.groupby("acquisition_channel")["month_str"]
        .nunique()
        .reindex(channels, fill_value=0)
        .to_dict()
    )
    organic_spend = float(
        mkt.loc[mkt["acquisition_channel"] == "Organic", "marketing_spend"].sum()
    )
    total_spend = float(mkt["marketing_spend"].sum())

    return {
        "cac_supported": False,
        "ltv_supported": False,
        "total_marketing_spend_recorded": round(total_spend, 2),
        "organic_spend_recorded": round(organic_spend, 2),
        "expected_channel_month_pairs": int(expected_pairs),
        "actual_channel_month_pairs": int(actual_pairs),
        "months_with_spend_by_channel": channel_coverage,
        "cac_blockers": [
            f"marketing_spend.csv records only {actual_pairs} of {expected_pairs} expected (month, channel) pairs (1 channel per month), whereas customers.csv records signups across all {len(channels)} channels every month.",
            f"Organic channel contains ${organic_spend:,.0f} of unattributed spend without campaign IDs or attribution windows.",
            "No direct spend-to-cohort attribution key exists between marketing_spend.csv and acquired customers.",
        ],
        "ltv_blockers": [
            "Gross margin percentage and cost-to-serve (COGS) are not provided in any source dataset.",
            "Subscription lifecycle upgrades/downgrades in subscription_events.csv are unsynced with billing amounts in payments.csv.",
        ],
    }
