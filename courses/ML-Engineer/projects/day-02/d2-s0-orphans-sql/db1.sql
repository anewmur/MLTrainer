CREATE TABLE devices(device_id INTEGER, model TEXT, owner_id INTEGER);
INSERT INTO devices VALUES (10, 'A', 1);
INSERT INTO devices VALUES (20, 'A', 3);
INSERT INTO devices VALUES (30, 'B', 4);
INSERT INTO devices VALUES (40, 'C', 99);
INSERT INTO devices VALUES (50, 'D', NULL);
INSERT INTO devices VALUES (60, 'D', NULL);

CREATE TABLE clients(client_id INTEGER, name TEXT, city TEXT, tier TEXT);
INSERT INTO clients VALUES (1, 'Ирина', 'SPb', 'silver');
INSERT INTO clients VALUES (2, 'Лев', 'Perm', NULL);
INSERT INTO clients VALUES (3, 'Григорий', 'SPb', NULL);
INSERT INTO clients VALUES (4, 'Вера', 'Kazan', 'gold');
INSERT INTO clients VALUES (5, 'Сергей', 'SPb', 'silver');
INSERT INTO clients VALUES (6, 'Валерия', 'Kazan', 'gold');
