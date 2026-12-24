CREATE TABLE devices(device_id INTEGER, model TEXT, owner_id INTEGER);
INSERT INTO devices VALUES (3, 'Z', NULL);
INSERT INTO devices VALUES (9, 'Q', 2);
INSERT INTO devices VALUES (1, 'Z', 2);

CREATE TABLE readings(reading_id INTEGER, device_id INTEGER, measured_at TEXT, value REAL);
INSERT INTO readings VALUES (6, 9, '2026', NULL);
INSERT INTO readings VALUES (8, 9, '2026', 0);
