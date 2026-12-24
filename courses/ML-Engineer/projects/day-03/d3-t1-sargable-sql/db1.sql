CREATE TABLE readings(reading_id INTEGER PRIMARY KEY, device_id INTEGER NOT NULL, measured_at TEXT NOT NULL, value REAL);
CREATE INDEX ix_readings_dev_ts ON readings(device_id, measured_at);

INSERT INTO readings VALUES
(1,10,'2025-10-01 00:00',12.0),
(2,10,'2025-10-01 12:01',18.0),
(3,10,'2025-10-01 23:59',30.0),
(4,10,'2025-10-02 00:00',100.0),
(5,20,'2025-10-01 10:00',50.0),
(6,10,'2025-10-01 15:00',NULL);
