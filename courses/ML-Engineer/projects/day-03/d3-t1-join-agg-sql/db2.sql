CREATE TABLE clients(client_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL, amount_kopecks INTEGER NOT NULL, status TEXT NOT NULL);
CREATE TABLE devices(device_id INTEGER PRIMARY KEY, owner_id INTEGER);

INSERT INTO clients VALUES
(10,'Алиса'),(20,'Борис'),(30,'Вера');

INSERT INTO orders VALUES
(101,10,5000,'paid'),
(102,10,5000,'paid'),
(103,10,7000,'canceled'),
(104,20,12000,'new'),
(105,99,99000,'paid');

INSERT INTO devices VALUES
(1,10),(2,10),(3,10),(4,20),(5,NULL),(6,99);
