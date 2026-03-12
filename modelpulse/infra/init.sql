-- Enable TimescaleDB
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Predictions hypertable
CREATE TABLE IF NOT EXISTS predictions (
    id          BIGSERIAL,
    model_id    TEXT NOT NULL,
    version     TEXT NOT NULL,
    input_hash  TEXT,
    output      TEXT,
    label       TEXT,
    latency_ms  FLOAT,
    confidence  FLOAT,
    timestamp   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
SELECT create_hypertable('predictions', 'timestamp', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_predictions_model ON predictions (model_id, version, timestamp DESC);

-- Drift scores
CREATE TABLE IF NOT EXISTS drift_scores (
    id          BIGSERIAL,
    model_id    TEXT NOT NULL,
    version     TEXT NOT NULL,
    psi_score   FLOAT NOT NULL,
    computed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
SELECT create_hypertable('drift_scores', 'computed_at', if_not_exists => TRUE);

-- Drift alerts
CREATE TABLE IF NOT EXISTS drift_alerts (
    id          BIGSERIAL PRIMARY KEY,
    model_id    TEXT NOT NULL,
    version     TEXT NOT NULL,
    psi_score   FLOAT NOT NULL,
    alerted_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notified    BOOLEAN DEFAULT FALSE
);

-- Failed events (dead-letter)
CREATE TABLE IF NOT EXISTS failed_events (
    id          BIGSERIAL PRIMARY KEY,
    raw_payload JSONB,
    error       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Experiments
CREATE TABLE IF NOT EXISTS experiments (
    id               BIGSERIAL PRIMARY KEY,
    name             TEXT NOT NULL,
    model_id         TEXT NOT NULL,
    version_a        TEXT NOT NULL,
    version_b        TEXT NOT NULL,
    start_time       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    end_time         TIMESTAMPTZ,
    winner_version   TEXT,
    decided_at       TIMESTAMPTZ,
    p_value          FLOAT
);
