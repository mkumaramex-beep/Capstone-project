PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS subscribers (
    subscriber_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    city TEXT NOT NULL,
    plan_id TEXT NOT NULL,
    contract TEXT NOT NULL,
    tenure_months INTEGER NOT NULL CHECK (tenure_months BETWEEN 1 AND 72),
    monthly_charges_inr REAL NOT NULL CHECK (monthly_charges_inr > 0),
    support_calls_30d INTEGER NOT NULL CHECK (support_calls_30d >= 0),
    autopay TEXT NOT NULL CHECK (autopay IN ('Yes', 'No')),
    signup_date TEXT NOT NULL,
    cancellation_reason TEXT NOT NULL,
    retention_offer_declined INTEGER NOT NULL,
    churned INTEGER NOT NULL,
    tenure_months_imputed INTEGER NOT NULL,
    monthly_charges_inr_imputed INTEGER NOT NULL,
    support_calls_30d_imputed INTEGER NOT NULL,
    billing_mismatch INTEGER NOT NULL,
    signup_date_invalid INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS monthly_usage (
    subscriber_id TEXT NOT NULL REFERENCES subscribers(subscriber_id),
    month TEXT NOT NULL,
    data_gb REAL NOT NULL CHECK (data_gb >= 0),
    PRIMARY KEY (subscriber_id, month)
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    subscriber_id TEXT NOT NULL REFERENCES subscribers(subscriber_id),
    created_at TEXT NOT NULL,
    category TEXT NOT NULL,
    channel TEXT NOT NULL,
    priority TEXT NOT NULL,
    city TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    resolution_hours REAL,
    text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY,
    agent_name TEXT NOT NULL,
    city TEXT NOT NULL,
    hours_before REAL NOT NULL,
    hours_after REAL NOT NULL
);
