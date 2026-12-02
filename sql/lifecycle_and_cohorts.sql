-- PostgreSQL: Lifecycle Upgrades/Downgrades & Monthly Customer Cohort Retention

-- 1) Event-Implied Expansion & Contraction MRR (valid in-window events only)
WITH plan_prices AS (
  SELECT 'Basic'::varchar AS plan, 29.00::numeric AS list_mrr
  UNION ALL SELECT 'Pro', 79.00
  UNION ALL SELECT 'Business', 149.00
)
SELECT
  TO_CHAR(DATE_TRUNC('month', e.event_date), 'YYYY-MM') AS month,
  COUNT(*) FILTER (WHERE e.event_type = 'upgrade') AS upgrades,
  COUNT(*) FILTER (WHERE e.event_type = 'downgrade') AS downgrades,
  ROUND(COALESCE(SUM(
    CASE
      WHEN e.event_type = 'upgrade'
      THEN (p_new.list_mrr - p_old.list_mrr) * (1.0 - s.discount_rate)
      ELSE 0
    END
  ), 0), 2) AS expansion_mrr,
  ROUND(COALESCE(SUM(
    CASE
      WHEN e.event_type = 'downgrade'
      THEN ABS(p_new.list_mrr - p_old.list_mrr) * (1.0 - s.discount_rate)
      ELSE 0
    END
  ), 0), 2) AS contraction_mrr
FROM subscription_events e
JOIN subscriptions s ON s.subscription_id = e.subscription_id
JOIN plan_prices p_old ON p_old.plan = e.old_plan
JOIN plan_prices p_new ON p_new.plan = e.new_plan
WHERE e.is_valid_in_window = TRUE
GROUP BY 1
ORDER BY 1;

-- 2) Monthly Customer Cohort Retention Matrix
WITH customer_cohorts AS (
  SELECT
    customer_id,
    DATE_TRUNC('month', MIN(start_date))::date AS cohort_month
  FROM subscriptions
  GROUP BY customer_id
),
months AS (
  SELECT generate_series(DATE '2024-01-01', DATE '2025-12-01', INTERVAL '1 month')::date AS month_start
),
cohort_sizes AS (
  SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size
  FROM customer_cohorts
  GROUP BY cohort_month
),
cohort_activity AS (
  SELECT
    cc.cohort_month,
    m.month_start,
    ((EXTRACT(YEAR FROM m.month_start) - EXTRACT(YEAR FROM cc.cohort_month)) * 12
     + (EXTRACT(MONTH FROM m.month_start) - EXTRACT(MONTH FROM cc.cohort_month)))::int AS months_since_start,
    COUNT(DISTINCT CASE
      WHEN DATE_TRUNC('month', s.start_date)::date <= m.month_start
       AND (s.end_date IS NULL OR DATE_TRUNC('month', s.end_date)::date > m.month_start)
      THEN s.customer_id
    END) AS active_customers
  FROM customer_cohorts cc
  JOIN subscriptions s ON s.customer_id = cc.customer_id
  JOIN months m ON m.month_start >= cc.cohort_month
  GROUP BY cc.cohort_month, m.month_start
)
SELECT
  TO_CHAR(ca.cohort_month, 'YYYY-MM') AS cohort_month,
  ca.months_since_start,
  ca.active_customers,
  cs.cohort_size,
  ROUND((ca.active_customers::NUMERIC / cs.cohort_size) * 100.0, 2) AS retention_pct
FROM cohort_activity ca
JOIN cohort_sizes cs ON cs.cohort_month = ca.cohort_month
ORDER BY ca.cohort_month, ca.months_since_start;
