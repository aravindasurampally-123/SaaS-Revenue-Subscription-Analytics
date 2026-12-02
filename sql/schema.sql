-- PostgreSQL schema for SaaS Revenue & Subscription Analytics
-- Matches the standardized interim tables produced in Week 1 (data/interim/).

CREATE TABLE IF NOT EXISTS customers (
  customer_id         VARCHAR(20) PRIMARY KEY,
  signup_date         DATE NOT NULL,
  acquisition_channel VARCHAR(50) NOT NULL,
  segment             VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
  subscription_id         VARCHAR(20) PRIMARY KEY,
  customer_id             VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
  plan                    VARCHAR(30) NOT NULL,
  start_date              DATE NOT NULL,
  end_date                DATE,
  status                  VARCHAR(20) NOT NULL CHECK (status IN ('active', 'cancelled')),
  billing_interval        VARCHAR(20) NOT NULL CHECK (billing_interval IN ('monthly', 'annual')),
  recurring_price         NUMERIC(12,2) NOT NULL CHECK (recurring_price > 0),
  discount_rate           NUMERIC(5,4) NOT NULL DEFAULT 0,
  currency                CHAR(3) NOT NULL,
  source_recurring_price  NUMERIC(12,2),
  price_unit_standardized BOOLEAN NOT NULL DEFAULT FALSE,
  normalized_mrr          NUMERIC(12,2)
);

CREATE TABLE IF NOT EXISTS subscription_events (
  event_id            VARCHAR(20) PRIMARY KEY,
  subscription_id     VARCHAR(20) NOT NULL REFERENCES subscriptions(subscription_id),
  customer_id         VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
  event_type          VARCHAR(30) NOT NULL CHECK (event_type IN ('upgrade', 'downgrade')),
  event_date          DATE NOT NULL,
  old_plan            VARCHAR(30) NOT NULL,
  new_plan            VARCHAR(30) NOT NULL,
  is_valid_in_window  BOOLEAN NOT NULL DEFAULT TRUE,
  validation_note     TEXT
);

CREATE TABLE IF NOT EXISTS payments (
  payment_id      VARCHAR(20) PRIMARY KEY,
  subscription_id VARCHAR(20) NOT NULL REFERENCES subscriptions(subscription_id),
  customer_id     VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
  payment_date    DATE NOT NULL,
  amount          NUMERIC(12,2) NOT NULL CHECK (amount > 0),
  currency        CHAR(3) NOT NULL,
  payment_status  VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS marketing_spend (
  month               DATE NOT NULL,
  acquisition_channel VARCHAR(50) NOT NULL,
  marketing_spend     NUMERIC(12,2) NOT NULL CHECK (marketing_spend >= 0),
  PRIMARY KEY (month, acquisition_channel)
);

CREATE INDEX IF NOT EXISTS idx_subs_dates ON subscriptions (start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_subs_customer ON subscriptions (customer_id);
CREATE INDEX IF NOT EXISTS idx_events_date ON subscription_events (event_date);
CREATE INDEX IF NOT EXISTS idx_payments_sub ON payments (subscription_id, payment_date);
