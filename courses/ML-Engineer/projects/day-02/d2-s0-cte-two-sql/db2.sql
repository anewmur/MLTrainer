CREATE TABLE orders(order_id INTEGER, client_id INTEGER, created_at TEXT, amount_kopecks INTEGER, status TEXT);
INSERT INTO orders VALUES (8, 2, '2026-01-01', 15000, 'paid');
INSERT INTO orders VALUES (2, 2, '2026-01-01', 15000, 'paid');
INSERT INTO orders VALUES (5, 7, '2026-01-01', 40000, 'new');
INSERT INTO orders VALUES (6, 4, '2026-01-01', 30000, 'paid');
INSERT INTO orders VALUES (1, 99, '2026-01-01', 10, 'new');
