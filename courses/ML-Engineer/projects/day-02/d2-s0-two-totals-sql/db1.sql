CREATE TABLE clients(client_id INTEGER, name TEXT, city TEXT, tier TEXT);
INSERT INTO clients VALUES (1, 'Ирина', 'SPb', 'silver');
INSERT INTO clients VALUES (2, 'Лев', 'Perm', NULL);
INSERT INTO clients VALUES (3, 'Григорий', 'SPb', NULL);
INSERT INTO clients VALUES (4, 'Вера', 'Kazan', 'gold');
INSERT INTO clients VALUES (5, 'Сергей', 'SPb', 'silver');
INSERT INTO clients VALUES (6, 'Валерия', 'Kazan', 'gold');

CREATE TABLE orders(order_id INTEGER, client_id INTEGER, created_at TEXT, amount_kopecks INTEGER, status TEXT);
INSERT INTO orders VALUES (1, 1, '2025-10-01 10:00', 55000, 'paid');
INSERT INTO orders VALUES (2, 1, '2025-10-03 14:30', 100000, 'paid');
INSERT INTO orders VALUES (3, 1, '2025-10-03 14:30', 100000, 'paid');
INSERT INTO orders VALUES (4, 2, '2025-10-01 11:00', 19999, 'new');
INSERT INTO orders VALUES (5, 2, '2025-10-02 12:00', 20000, 'canceled');
INSERT INTO orders VALUES (6, 3, '2025-10-01 09:00', 90000, 'paid');
INSERT INTO orders VALUES (7, 3, '2025-10-02 15:00', 150050, 'paid');
INSERT INTO orders VALUES (8, 4, '2025-10-03 10:30', 30000, 'paid');
INSERT INTO orders VALUES (9, 4, '2025-10-04 10:30', 30000, 'new');
INSERT INTO orders VALUES (10, 6, '2025-09-29 12:35', 18000, 'paid');
INSERT INTO orders VALUES (11, 6, '2025-10-03 11:00', 8500, 'canceled');

CREATE TABLE devices(device_id INTEGER, model TEXT, owner_id INTEGER);
INSERT INTO devices VALUES (10, 'A', 1);
INSERT INTO devices VALUES (20, 'A', 3);
INSERT INTO devices VALUES (30, 'B', 4);
INSERT INTO devices VALUES (40, 'C', 99);
INSERT INTO devices VALUES (50, 'D', NULL);
INSERT INTO devices VALUES (60, 'D', NULL);
