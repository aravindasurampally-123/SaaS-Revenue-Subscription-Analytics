-- PostgreSQL: Monthly MRR, New/Churned MRR, Customer Churn Rate, and Revenue Churn Rate
-- Assumes ``subscriptions`` has been loaded from standardized ``subscriptions_clean.csv``
-- where annual ``recurring_price`` represents the 12-month billed price.

WITH months AS (
  SELECT
    generate_series(DATE '2024-01-01', DATE '2025-12-01', INTERVAL '1 month')::date AS month_start,
    (generate_series(DATE '2024-01-01', DATE '2025-12-01', INTERVAL '1 month')
      + INTERVAL '1 month - 1 day')::date AS month_end
),
sub_mrr AS (
  SELECT
    s.*,
    CASE
      WHEN s.billing_interval = 'annual' THEN ROUND(s.recurring_price / 12.0, 2)
      ELSE ROUND(s.recurring_price, 2)
    END AS mrr_amount
  FROM subscriptions s
),
monthly_active AS (
  SELECT
    m.month_start,
    SUM(sm.mrr_amount) AS mrr,
    COUNT(DISTINCT sm.subscription_id) AS active_subscriptions,
    COUNT(DISTINCT sm.customer_id) AS active_customers
  FROM months m
  LEFT JOIN sub_mrr sm
    ON sm.start_date <= m.month_end
   AND (sm.end_date IS NULL OR sm.end_date > m.month_end)
  GROUP BY m.month_start
),
monthly_new AS (
  SELECT
    m.month_start,
    COUNT(sm.subscription_id) AS new_subscriptions,
    COALESCE(SUM(sm.mrr_amount), 0) AS new_mrr
  FROM months m
  LEFT JOIN sub_mrr sm
    ON sm.start_date >= m.month_start
   AND sm.start_date <= m.month_end
  GROUP BY m.month_start
),
monthly_cancelled AS (
  SELECT
    m.month_start,
    COUNT(sm.subscription_id) AS cancellations,
    COUNT(DISTINCT sm.customer_id) AS cancelled_customers,
    COALESCE(SUM(sm.mrr_amount), 0) AS churned_mrr
  FROM months m
  LEFT JOIN sub_mrr sm
    ON sm.end_date IS NOT NULL
   AND sm.end_date >= m.month_start
   AND sm.end_date <= m.month_end
  GROUP BY m.month_start
),
combined AS (
  SELECT
    TO_CHAR(a.month_start, 'YYYY-MM') AS month,
    ROUND(COALESCE(a.mrr, 0), 2) AS mrr,
    a.active_subscriptions,
    a.active_customers,
    n.new_subscriptions,
    c.cancellations,
    ROUND(n.new_mrr, 2) AS new_mrr,
    ROUND(c.churned_mrr, 2) AS churned_mrr,
    c.cancelled_customers,
    LAG(a.active_customers) OVER (ORDER BY a.month_start) AS prev_active_customers,
    LAG(a.mrr) OVER (ORDER BY a.month_start) AS prev_mrr
  FROM monthly_active a
  JOIN monthly_new n ON n.month_start = a.month_start
  JOIN monthly_cancelled c ON c.month_start = a.month_start
)
SELECT
  month,
  mrr,
  ROUND(mrr * 12.0, 2) AS arr,
  active_subscriptions,
  active_customers,
  new_subscriptions,
  cancellations,
  new_mrr,
  churned_mrr,
  CASE
    WHEN prev_active_customers > 0
    THEN ROUND((cancelled_customers::NUMERIC / prev_active_customers) * 100.0, 2)
    ELSE 0.00
  END AS customer_churn_rate_pct,
  CASE
    WHEN prev_mrr > 0
    THEN ROUND((churned_mrr / prev_mrr) * 100.0, 2)
    ELSE 0.00
  END AS gross_revenue_churn_rate_pct
FROM combined
ORDER BY month;
