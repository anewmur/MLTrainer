CREATE TABLE readings(reading_id INTEGER PRIMARY KEY, device_id INTEGER NOT NULL, measured_at TEXT NOT NULL, value REAL);
CREATE INDEX ix_readings_dev_ts ON readings(device_id, measured_at);

INSERT INTO readings VALUES
(1,10,'2025-09-30 23:59',99.0),
(2,10,'2025-10-01 00:00',10.0),
(3,10,'2025-10-01 23:59:59',20.0),
(4,10,'2025-10-02 00:00:00',88.0),
(5,10,'2025-10-01 12:00',NULL);
INSERT INTO readings VALUES(6,7,'2025-10-31 23:59:59',0),(7,8,'2025-10-10 12:00',NULL),(8,7,'2025-11-01 00:00',50);
