# Four-week implementation plan

## Week 1 — Data ingestion and quality audit
- Inventory customer, subscription, event, payment, and marketing files.
- Check identifiers, duplicates, missing IDs, statuses, overlapping periods, invalid prices, currencies, and date boundaries.
- Preserve raw files; document cleaning decisions and data dictionary.
- Deliver: source inventory, quality report, cleaned interim tables, initial EDA.

## Week 2 — MRR, subscription movements, and churn
- Normalize monthly and annual billing.
- Produce month-end active snapshots and MRR.
- Calculate new subscriptions, cancellations, new MRR, customer churn, and revenue churn.
- Validate with manually checked examples.
- Deliver: monthly KPI tables, scripts, metric dictionary.

## Week 3 — Cohort retention and growth efficiency
- Group customers by first subscription month.
- Produce cohort retention by month age.
- Compare segments only where sample sizes support it.
- Do not claim CAC/LTV without attributable acquisition spend, customer revenue, and margin.
- Forecast only with sufficient consistent history and a baseline.
- Deliver: cohort analysis, trend charts, justified growth analysis.

## Week 4 — BI dashboard and recommendations
- Build Power BI pages: Revenue Overview, Subscription Lifecycle, Retention, Growth Efficiency.
- Import processed CSVs; add date and segment filters where source fields permit.
- Document definitions, missing data, and limitations.
- Deliver: PBIX or accessible export, report, repository, presentation.
