CREATE TABLE clients(client_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL, amount_kopecks INTEGER NOT NULL, status TEXT NOT NULL);
CREATE TABLE devices(device_id INTEGER PRIMARY KEY, owner_id INTEGER);

INSERT INTO clients VALUES
(1,'Ирина'),(2,'Лев'),(3,'Анна'),(4,'Павел'),(5,'Сергей'),(6,'Валерия');

INSERT INTO orders VALUES
(1,1,55000,'paid'),
(2,1,100000,'paid'),
(3,1,100000,'paid'),
(4,2,19999,'new'),
(5,2,20000,'canceled'),
(6,3,90000,'paid'),
(7,3,150050,'paid'),
(8,4,30000,'paid'),
(9,4,30000,'new'),
(10,6,18000,'paid'),
(11,6,8500,'canceled');

INSERT INTO devices VALUES
(10,1),(15,1),(20,3),(30,4),(40,99),(50,NULL),(60,NULL);
