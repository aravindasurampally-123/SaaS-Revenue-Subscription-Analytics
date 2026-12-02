"""End-to-end SaaS Revenue & Subscription Analytics pipeline (Weeks 1–4)."""

from pathlib import Path
import json
import pandas as pd

from src.ingestion import load_raw_datasets
from src.cleaning import audit_and_clean
from src.kpis import (
    build_monthly_kpis,
    build_monthly_subscription_snapshots,
    build_lifecycle_events_enriched,
    build_cohort_retention,
    build_cohort_retention_by_plan,
)
from src.forecasting import evaluate_and_forecast_mrr, audit_cac_ltv_feasibility
from src.reporting import create_charts, write_report

ROOT = Path(__file__).resolve().parents[1]


def run_pipeline(root_dir: Path | str = ROOT) -> dict:
    """Execute ingestion, cleaning, KPI modeling, cohort analysis, forecasting, and reporting."""
    base = Path(root_dir)
    raw = base / "data" / "raw"
    interim = base / "data" / "interim"
    processed = base / "data" / "processed"
    figures = base / "reports" / "figures"

    interim.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    # Week 1: Ingestion & Quality Audit
    raw_datasets = load_raw_datasets(raw)
    cleaned, inventory, quality_findings = audit_and_clean(
        raw_datasets,
        interim_dir=interim,
        report_path=base / "reports" / "data_quality_report.md",
    )

    customers = cleaned["customers"]
    subs = cleaned["subscriptions"]
    events = cleaned["subscription_events"]
    marketing = cleaned["marketing_spend"]

    # Week 2: Revenue, Movements & Churn
    monthly = build_monthly_kpis(subs, events)
    snapshots = build_monthly_subscription_snapshots(subs, customers)
    events_enriched = build_lifecycle_events_enriched(events, subs, customers)

    # Week 3: Cohort Retention, Plan Comparison, Forecasting & CAC/LTV Audit
    cohorts = build_cohort_retention(subs)
    cohort_by_plan = build_cohort_retention_by_plan(subs)
    forecast_df, forecast_diag = evaluate_and_forecast_mrr(monthly, horizon=6)
    cac_ltv_audit = audit_cac_ltv_feasibility(customers, marketing)

    # Export Power BI & Dashboard processed datasets
    monthly.to_csv(processed / "monthly_kpis.csv", index=False)
    snapshots.to_csv(processed / "subscription_monthly_snapshots.csv", index=False)
    events_enriched.to_csv(processed / "subscription_events_clean.csv", index=False)
    cohorts.to_csv(processed / "cohort_retention.csv", index=False)
    cohort_by_plan.to_csv(processed / "cohort_retention_by_plan.csv", index=False)
    if not forecast_df.empty:
        forecast_df.to_csv(processed / "mrr_forecast.csv", index=False)

    pd.DataFrame([forecast_diag]).to_csv(
        processed / "forecast_diagnostics.csv", index=False
    )
    (processed / "cac_ltv_audit.json").write_text(
        json.dumps(cac_ltv_audit, indent=2), encoding="utf-8"
    )

    # Week 4: Figures & Analytical Report
    create_charts(
        monthly=monthly,
        cohorts=cohorts,
        out_dir=figures,
        cohort_by_plan=cohort_by_plan,
        forecast_df=forecast_df,
        snapshots=snapshots,
    )
    write_report(
        monthly=monthly,
        cohorts=cohorts,
        path=base / "reports" / "revenue_analysis_report.md",
        cohort_by_plan=cohort_by_plan,
        forecast_diag=forecast_diag,
        cac_ltv_audit=cac_ltv_audit,
        snapshots=snapshots,
    )

    print("Pipeline completed successfully. Outputs written to data/interim/, data/processed/, and reports/.")
    return {
        "inventory": inventory,
        "quality_findings": quality_findings,
        "monthly": monthly,
        "snapshots": snapshots,
        "cohorts": cohorts,
        "cohort_by_plan": cohort_by_plan,
        "forecast_df": forecast_df,
        "forecast_diag": forecast_diag,
        "cac_ltv_audit": cac_ltv_audit,
    }


if __name__ == "__main__":
    run_pipeline()
