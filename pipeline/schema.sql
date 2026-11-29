CREATE TABLE IF NOT EXISTS sensor_events (
    event_id UUID PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL,
    sensor_id TEXT NOT NULL,
    facility TEXT NOT NULL,
    cargo_type TEXT NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    humidity_pct DOUBLE PRECISION NOT NULL,
    door_open BOOLEAN NOT NULL,
    battery_pct DOUBLE PRECISION NOT NULL,
    scenario TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS sensor_events_time ON sensor_events (occurred_at DESC);
CREATE INDEX IF NOT EXISTS sensor_events_sensor_time ON sensor_events (sensor_id, occurred_at DESC);
CREATE TABLE IF NOT EXISTS sensor_analytics (
    event_id UUID PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL,
    sensor_id TEXT NOT NULL,
    facility TEXT NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    rolling_mean_c DOUBLE PRECISION NOT NULL,
    forecast_c DOUBLE PRECISION NOT NULL,
    residual_c DOUBLE PRECISION NOT NULL,
    residual_variance DOUBLE PRECISION NOT NULL,
    anomaly_score DOUBLE PRECISION NOT NULL,
    sample_count INTEGER NOT NULL,
    model_ready BOOLEAN NOT NULL,
    threshold_alert BOOLEAN NOT NULL,
    sequence_anomaly BOOLEAN NOT NULL,
    alert_reason TEXT NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS sensor_analytics_time ON sensor_analytics (occurred_at DESC);
CREATE INDEX IF NOT EXISTS sensor_analytics_sensor_time ON sensor_analytics (sensor_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS sensor_analytics_sensor_sequence ON sensor_analytics (sensor_id, sample_count DESC);
