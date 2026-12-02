"""Integration & Week 3 tests for forecasting, CAC/LTV audit, and full pipeline."""

from pathlib import Path
import pandas as pd
from src.forecasting import evaluate_and_forecast_mrr, audit_cac_ltv_feasibility
from src.pipeline import run_pipeline


def test_forecasting_requires_minimum_history():
    short_df = pd.DataFrame(
        {"month": ["2024-01", "2024-02", "2024-03"], "mrr": [100.0, 200.0, 300.0]}
    )
    fcst, diag = evaluate_and_forecast_mrr(short_df)
    assert fcst.empty
    assert diag["supported"] is False


def test_forecasting_linear_series_backtest():
    months = pd.date_range("2024-01-01", periods=24, freq="MS").strftime("%Y-%m")
    df = pd.DataFrame({"month": months, "mrr": [500.0 + 400.0 * i for i in range(24)]})
    fcst, diag = evaluate_and_forecast_mrr(df, horizon=6)
    assert diag["supported"] is True
    assert diag["r_squared"] > 0.99
    assert diag["holdout_mape_pct"] < 1.0
    assert len(fcst[fcst["record_type"] == "forecast"]) == 6


def test_full_pipeline_runs_on_project_data():
    root = Path(__file__).resolve().parents[1]
    outputs = run_pipeline(root)

    monthly = outputs["monthly"]
    assert len(monthly) == 24
    assert monthly.iloc[0]["month"] == "2024-01"
    assert monthly.iloc[-1]["month"] == "2025-12"
    # Dec 2025 verified MRR with annual price unit fix: $10,280.50
    assert monthly.iloc[-1]["mrr"] == 10280.50
    assert outputs["cac_ltv_audit"]["cac_supported"] is False
    assert (root / "reports" / "revenue_analysis_report.md").exists()
    assert (root / "reports" / "data_quality_report.md").exists()
    assert (root / "data" / "processed" / "subscription_monthly_snapshots.csv").exists()
