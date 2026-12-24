CREATE TABLE devices(device_id INTEGER, model TEXT, owner_id INTEGER);
INSERT INTO devices VALUES (3, 'Z', NULL);
INSERT INTO devices VALUES (9, 'Q', 2);
INSERT INTO devices VALUES (1, 'Z', 2);

CREATE TABLE clients(client_id INTEGER, name TEXT, city TEXT, tier TEXT);
INSERT INTO clients VALUES (9, 'Ю', 'Омск', NULL);
INSERT INTO clients VALUES (2, 'Б', 'СПб', '');
INSERT INTO clients VALUES (7, 'Я', 'Уфа', 'gold');
INSERT INTO clients VALUES (4, 'Б', 'СПб', 'silver');
