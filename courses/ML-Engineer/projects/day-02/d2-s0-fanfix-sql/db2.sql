CREATE TABLE clients(client_id INTEGER, name TEXT, city TEXT, tier TEXT);
INSERT INTO clients VALUES (9, 'Ю', 'Омск', NULL);
INSERT INTO clients VALUES (2, 'Б', 'СПб', '');
INSERT INTO clients VALUES (7, 'Я', 'Уфа', 'gold');
INSERT INTO clients VALUES (4, 'Б', 'СПб', 'silver');

CREATE TABLE orders(order_id INTEGER, client_id INTEGER, created_at TEXT, amount_kopecks INTEGER, status TEXT);
INSERT INTO orders VALUES (8, 2, '2026-01-01', 15000, 'paid');
INSERT INTO orders VALUES (2, 2, '2026-01-01', 15000, 'paid');
INSERT INTO orders VALUES (5, 7, '2026-01-01', 40000, 'new');
INSERT INTO orders VALUES (6, 4, '2026-01-01', 30000, 'paid');
INSERT INTO orders VALUES (1, 99, '2026-01-01', 10, 'new');

CREATE TABLE devices(device_id INTEGER, model TEXT, owner_id INTEGER);
INSERT INTO devices VALUES (3, 'Z', NULL);
INSERT INTO devices VALUES (9, 'Q', 2);
INSERT INTO devices VALUES (1, 'Z', 2);
