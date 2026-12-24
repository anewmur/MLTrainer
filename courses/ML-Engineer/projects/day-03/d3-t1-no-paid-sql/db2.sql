CREATE TABLE clients(client_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL, amount_kopecks INTEGER NOT NULL, status TEXT NOT NULL);
CREATE TABLE devices(device_id INTEGER PRIMARY KEY, owner_id INTEGER);

INSERT INTO clients VALUES
(1,'А'),(2,'Б'),(3,'В'),(4,'Г');

INSERT INTO orders VALUES
(1,1,1000,'new'),
(2,1,2000,'canceled'),
(3,2,3000,'paid'),
(4,4,4000,'canceled');

INSERT INTO devices VALUES
(10,1),(11,1),(12,2),(13,NULL),(14,99);
INSERT INTO devices VALUES(15,1);
