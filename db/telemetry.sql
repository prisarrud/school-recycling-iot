ALTER TABLE collector_readings
    ADD COLUMN IF NOT EXISTS message_id UUID,
    ADD COLUMN IF NOT EXISTS run_id UUID,
    ADD COLUMN IF NOT EXISTS cycle INTEGER,
    ADD COLUMN IF NOT EXISTS event_type TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS collector_readings_message_id_idx
    ON collector_readings (message_id);

CREATE INDEX IF NOT EXISTS collector_readings_run_cycle_time_idx
    ON collector_readings (run_id, collector_id, cycle, measured_at);
