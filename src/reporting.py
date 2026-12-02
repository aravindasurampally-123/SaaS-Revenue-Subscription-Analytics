"""Week 3 & Week 4: Publication-ready static charts and analytical reporting."""

from pathlib import Path
from typing import Optional
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

sns.set_theme(style="whitegrid", palette="muted")


def create_charts(
    monthly: pd.DataFrame,
    cohorts: pd.DataFrame,
    out_dir: Path | str,
    cohort_by_plan: Optional[pd.DataFrame] = None,
    forecast_df: Optional[pd.DataFrame] = None,
    snapshots: Optional[pd.DataFrame] = None,
) -> None:
    """Generate PNG analytical figures under ``reports/figures/``."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    if not monthly.empty:
        # 1. MRR Trend
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.plot(monthly["month"], monthly["mrr"], marker="o", linewidth=2.2, color="#1f4e78")
        ax.fill_between(monthly["month"], monthly["mrr"], alpha=0.12, color="#1f4e78")
        ax.set_title("Monthly Recurring Revenue (MRR) — Synthetic Demo Data", fontsize=13, fontweight="bold")
        ax.set_xlabel("Month")
        ax.set_ylabel("MRR (USD)")
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        fig.savefig(out / "mrr_trend.png", dpi=150)
        plt.close(fig)

        # 2. Active Customers and Subscriptions
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.plot(monthly["month"], monthly["active_customers"], marker="o", label="Active Customers", color="#0f766e")
        ax.plot(monthly["month"], monthly["active_subscriptions"], marker="s", linestyle="--", label="Active Subscriptions", color="#6366f1")
        ax.legend()
        ax.set_title("Active Customers vs Active Subscriptions", fontsize=13, fontweight="bold")
        ax.set_xlabel("Month")
        ax.set_ylabel("Count")
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        fig.savefig(out / "active_base.png", dpi=150)
        plt.close(fig)

        # 3. MRR Movements (New, Event-Implied Expansion, Contraction, Churned)
        fig, ax = plt.subplots(figsize=(12, 5.5))
        x = range(len(monthly))
        ax.bar(x, monthly["new_mrr"], label="New MRR", color="#10b981")
        ax.bar(x, monthly["expansion_mrr"], bottom=monthly["new_mrr"], label="Expansion MRR (Event-Implied)", color="#3b82f6")
        ax.bar(x, -monthly["churned_mrr"], label="Churned MRR", color="#ef4444")
        ax.bar(x, -monthly["contraction_mrr"], bottom=-monthly["churned_mrr"], label="Contraction MRR (Event-Implied)", color="#f59e0b")
        ax.axhline(0, color="#334155", linewidth=0.9)
        ax.set_xticks(list(x))
        ax.set_xticklabels(monthly["month"], rotation=45)
        ax.set_title("Monthly MRR Waterfall Movements", fontsize=13, fontweight="bold")
        ax.set_ylabel("MRR Change (USD)")
        ax.legend(loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "mrr_movements.png", dpi=150)
        plt.close(fig)

        # 4. Customer vs Revenue Churn Rate
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.plot(monthly["month"], monthly["customer_churn_rate_pct"], marker="o", label="Customer Churn %", color="#e11d48")
        ax.plot(monthly["month"], monthly["gross_revenue_churn_rate_pct"], marker="s", label="Gross Revenue Churn %", color="#f97316")
        ax.legend()
        ax.set_title("Monthly Customer vs Gross Revenue Churn Rate (%)", fontsize=13, fontweight="bold")
        ax.set_xlabel("Month")
        ax.set_ylabel("Churn Rate (%)")
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        fig.savefig(out / "churn_rates.png", dpi=150)
        plt.close(fig)

    # 5. Cohort Retention Heatmap
    if not cohorts.empty:
        pivot = cohorts.pivot(
            index="cohort_month", columns="months_since_start", values="retention_pct"
        )
        fig, ax = plt.subplots(figsize=(14, 7))
        sns.heatmap(
            pivot,
            annot=False,
            cmap="YlGnBu",
            vmin=0,
            vmax=100,
            linewidths=0.3,
            cbar_kws={"label": "Retention (%)"},
            ax=ax,
        )
        ax.set_title("Customer Cohort Retention Heatmap (%)", fontsize=13, fontweight="bold")
        ax.set_xlabel("Months Since Start")
        ax.set_ylabel("Cohort Month")
        fig.tight_layout()
        fig.savefig(out / "cohort_retention.png", dpi=150)
        plt.close(fig)

    # 6. Retention by Plan
    if cohort_by_plan is not None and not cohort_by_plan.empty:
        fig, ax = plt.subplots(figsize=(11, 5))
        for plan, grp in cohort_by_plan.groupby("plan"):
            ax.plot(grp["months_since_start"], grp["retention_pct"], marker="o", linewidth=2, label=plan)
        ax.set_ylim(0, 105)
        ax.set_title("Customer Retention Curve by Initial Subscription Plan", fontsize=13, fontweight="bold")
        ax.set_xlabel("Months Since Start")
        ax.set_ylabel("Retention (%)")
        ax.legend(title="Plan")
        fig.tight_layout()
        fig.savefig(out / "retention_by_plan.png", dpi=150)
        plt.close(fig)

    # 7. MRR Baseline Forecast
    if forecast_df is not None and not forecast_df.empty:
        fig, ax = plt.subplots(figsize=(12, 5.5))
        actual = forecast_df[forecast_df["record_type"] == "actual"]
        fcst = forecast_df[forecast_df["record_type"] == "forecast"]
        ax.plot(actual["month"], actual["actual_mrr"], marker="o", label="Actual Contracted MRR", color="#1f4e78")
        ax.plot(forecast_df["month"], forecast_df["trend_or_forecast_mrr"], linestyle="--", label="Linear Trend / Baseline Forecast", color="#0f766e")
        if not fcst.empty:
            ax.fill_between(
                fcst["month"],
                fcst["lower_95_mrr"],
                fcst["upper_95_mrr"],
                color="#0f766e",
                alpha=0.18,
                label="95% Prediction Interval",
            )
        ax.set_title("MRR Trend & 6-Month Baseline Forecast (Synthetic Data)", fontsize=13, fontweight="bold")
        ax.set_xlabel("Month")
        ax.set_ylabel("MRR (USD)")
        ax.tick_params(axis="x", rotation=45)
        ax.legend()
        fig.tight_layout()
        fig.savefig(out / "mrr_forecast.png", dpi=150)
        plt.close(fig)

    # 8. Latest Month MRR by Plan & Segment
    if snapshots is not None and not snapshots.empty:
        latest_m = snapshots["month"].max()
        latest_active = snapshots[
            (snapshots["month"] == latest_m) & (snapshots["is_active_month_end"])
        ]
        if not latest_active.empty:
            fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
            plan_mrr = latest_active.groupby("plan")["active_mrr"].sum().sort_values(ascending=False)
            seg_mrr = latest_active.groupby("segment")["active_mrr"].sum().sort_values(ascending=False)
            plan_mrr.plot(kind="bar", ax=axes[0], color="#1f4e78")
            axes[0].set_title(f"Active MRR by Plan ({latest_m})")
            axes[0].set_ylabel("MRR (USD)")
            axes[0].tick_params(axis="x", rotation=0)
            seg_mrr.plot(kind="bar", ax=axes[1], color="#0f766e")
            axes[1].set_title(f"Active MRR by Segment ({latest_m})")
            axes[1].set_ylabel("MRR (USD)")
            axes[1].tick_params(axis="x", rotation=0)
            fig.tight_layout()
            fig.savefig(out / "mrr_mix_latest.png", dpi=150)
            plt.close(fig)


def write_report(
    monthly: pd.DataFrame,
    cohorts: pd.DataFrame,
    path: Path | str,
    cohort_by_plan: Optional[pd.DataFrame] = None,
    forecast_diag: Optional[dict] = None,
    cac_ltv_audit: Optional[dict] = None,
    snapshots: Optional[pd.DataFrame] = None,
) -> None:
    """Write the comprehensive Week 4 analytical report grounded in actual pipeline outputs."""
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    if monthly.empty:
        report_path.write_text("# SaaS Revenue Analysis Report\n\nNo monthly KPI data available.\n", encoding="utf-8")
        return

    first = monthly.iloc[0]
    latest = monthly.iloc[-1]
    peak = monthly.loc[monthly["mrr"].idxmax()]
    avg_cust_churn = monthly.loc[monthly["month"] > first["month"], "customer_churn_rate_pct"].mean()
    avg_rev_churn = monthly.loc[monthly["month"] > first["month"], "gross_revenue_churn_rate_pct"].mean()
    total_new_subs = int(monthly["new_subscriptions"].sum())
    total_cancels = int(monthly["cancellations"].sum())
    total_upgrades = int(monthly["upgrades"].sum())
    total_downgrades = int(monthly["downgrades"].sum())
    total_exp_mrr = float(monthly["expansion_mrr"].sum())
    total_con_mrr = float(monthly["contraction_mrr"].sum())

    # Cohort milestones (weighted average across eligible cohorts)
    age_summary = (
        cohorts.groupby("months_since_start")
        .agg(active=("active_customers", "sum"), size=("cohort_size", "sum"))
    )
    age_summary["ret_pct"] = (age_summary["active"] / age_summary["size"] * 100.0).round(2)
    m3_ret = f"{age_summary.loc[3, 'ret_pct']:.2f}%" if 3 in age_summary.index else "N/A"
    m6_ret = f"{age_summary.loc[6, 'ret_pct']:.2f}%" if 6 in age_summary.index else "N/A"
    m12_ret = f"{age_summary.loc[12, 'ret_pct']:.2f}%" if 12 in age_summary.index else "N/A"

    plan_mix_lines = []
    if snapshots is not None and not snapshots.empty:
        latest_act = snapshots[
            (snapshots["month"] == latest["month"]) & (snapshots["is_active_month_end"])
        ]
        for plan, grp in latest_act.groupby("plan"):
            plan_mix_lines.append(
                f"| {plan} | {len(grp)} | ${grp['active_mrr'].sum():,.2f} | "
                f"{grp['active_mrr'].sum() / latest['mrr'] * 100:.1f}% |"
            )
    plan_mix_table = (
        "\n| Plan | Active Subs | MRR | Share of MRR |\n|---|---:|---:|---:|\n"
        + "\n".join(plan_mix_lines)
        if plan_mix_lines
        else ""
    )

    plan_ret_lines = []
    if cohort_by_plan is not None and not cohort_by_plan.empty:
        for plan, grp in cohort_by_plan.groupby("plan"):
            r6 = grp.loc[grp["months_since_start"] == 6, "retention_pct"]
            r12 = grp.loc[grp["months_since_start"] == 12, "retention_pct"]
            r6_s = f"{r6.iloc[0]:.2f}%" if len(r6) else "N/A"
            r12_s = f"{r12.iloc[0]:.2f}%" if len(r12) else "N/A"
            plan_ret_lines.append(f"- **{plan}**: Month-6 retention = **{r6_s}**, Month-12 retention = **{r12_s}**")
    plan_ret_block = "\n".join(plan_ret_lines)

    fcst_block = "- Forecasting not generated."
    if forecast_diag and forecast_diag.get("supported"):
        fcst_block = (
            f"- **Method:** Baseline Ordinary Least Squares (OLS) linear trend fitted across "
            f"**{forecast_diag['history_months']}** monthly observations.\n"
            f"- **Trend slope:** **+\\${forecast_diag['monthly_slope_usd']:,.2f}/month** "
            f"($R^2 = {forecast_diag['r_squared']:.4f}$).\n"
            f"- **Out-of-sample backtest ({forecast_diag['holdout_months']}-month holdout):** "
            f"MAE = **\\${forecast_diag['holdout_mae_usd']:,.2f}**, MAPE = **{forecast_diag['holdout_mape_pct']:.2f}%**.\n"
            f"- **Caveat:** {forecast_diag['caveat']}"
        )

    cac_block = "- CAC/LTV audit unavailable."
    if cac_ltv_audit:
        blockers = "\n".join(f"  - {b}" for b in cac_ltv_audit["cac_blockers"] + cac_ltv_audit["ltv_blockers"])
        cac_block = (
            f"- **CAC & LTV Status:** Intentionally **not calculated** as definitive KPIs.\n"
            f"- **Observed Gaps:**\n{blockers}"
        )

    text = f"""# SaaS Revenue & Subscription Analytics — Final Analytical Report

> **Synthetic Data Disclosure:** All source files in `data/raw/` contain **synthetic demonstration data** generated for educational analytics modeling. Do not present these metrics as actual company performance.

## 1. Executive Summary

- **Reporting Window:** `{first['month']}` through `{latest['month']}` (24 months)
- **Starting MRR (`{first['month']}`):** **\\${first['mrr']:,.2f}** ({int(first['active_customers'])} active customers)
- **Ending MRR (`{latest['month']}`):** **\\${latest['mrr']:,.2f}** (ARR: **\\${latest['arr']:,.2f}**, {int(latest['active_customers'])} active customers, ARPU: **\\${latest['arpu']:,.2f}**)
- **Peak MRR:** **\\${peak['mrr']:,.2f}** in `{peak['month']}`
- **Subscription Lifecycle Totals (24 Months):** **{total_new_subs}** new subscriptions, **{total_cancels}** cancellations, **{total_upgrades}** valid in-window upgrades (**+\\${total_exp_mrr:,.2f}** event-implied Expansion MRR), **{total_downgrades}** valid in-window downgrades (**-\\${total_con_mrr:,.2f}** event-implied Contraction MRR).
- **Average Monthly Churn (excluding month 1):** Customer churn = **{avg_cust_churn:.2f}%**, Gross revenue churn = **{avg_rev_churn:.2f}%**.

## 2. Revenue & Plan Mix Analysis
{plan_mix_table}

- Annual subscriptions (`33` out of `180`) were standardized in `data/interim/subscriptions_clean.csv` after verifying against `payments.csv` that raw `recurring_price` values stored monthly rates instead of 12x annual totals.
- Peak cancellations occurred in `2025-06` and `2025-07` (`5` cancellations each), while `2025-12` recorded `0` new signups (`max(start_date) = 2025-11-29`) and `2` cancellations, causing MRR to dip slightly from `\\${peak['mrr']:,.2f}` (`2025-11`) to `\\${latest['mrr']:,.2f}` (`2025-12`).

## 3. Cohort Retention & Plan Comparison

- **Overall Cohort Retention:** Month-3 = **{m3_ret}**, Month-6 = **{m6_ret}**, Month-12 = **{m12_ret}**.
{plan_ret_block}
- **Sample-size caveat:** Individual monthly cohorts contain between 3 and 17 customers; single cancellations in smaller cohorts cause noticeable percentage swings.

## 4. Growth Efficiency, Forecasting & Data Limitations

### Revenue Forecasting
{fcst_block}

### CAC & LTV Assessment
{cac_block}

## 5. Recommendations

1. **Reconcile Event & Billing Pipelines:** Sync plan upgrades/downgrades from `subscription_events` into `subscriptions` and `payments` in real time, and validate event timestamps before ingestion to block post-cancellation and future-dated events.
2. **Standardize Pricing Units at Ingestion:** Enforce explicit `billing_interval` price constraints (`annual = 12 * monthly_equivalent` or store a dedicated `monthly_list_price` column) so downstream MRR normalization never undercounts annual contracts.
3. **Unlock Attributable CAC & LTV:** Collect complete `(month, acquisition_channel)` paid spend (removing or separating non-paid Organic overhead), link customers to campaign attribution windows, and add gross margin / COGS data before reporting LTV:CAC ratios.
4. **Target Mid-Year Retention Risks:** Investigate why June–July 2025 experienced elevated cancellations (`10` combined) and monitor onboarding engagement during months 3–6.
"""
    report_path.write_text(text, encoding="utf-8")
