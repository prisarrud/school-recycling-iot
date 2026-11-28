CREATE TABLE collector_readings (
    reading_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    collector_id TEXT NOT NULL,
    measured_at TIMESTAMPTZ NOT NULL,
    fill_level NUMERIC NOT NULL CHECK (fill_level BETWEEN 0 AND 100)
);

CREATE INDEX collector_readings_collector_measured_at_idx
    ON collector_readings (collector_id, measured_at DESC);
