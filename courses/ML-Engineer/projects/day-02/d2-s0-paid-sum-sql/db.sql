CREATE TABLE clients(client_id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, tier TEXT);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL, created_at TEXT NOT NULL, amount_kopecks INTEGER NOT NULL, status TEXT NOT NULL);

INSERT INTO clients VALUES
(1,'Ирина','SPb','silver'),
(2,'Лев','Perm',NULL),
(3,'Григорий','SPb',NULL),
(4,'Вера','Kazan','gold'),
(5,'Сергей','SPb','silver'),
(6,'Валерия','Kazan','gold');

INSERT INTO orders VALUES
(1,1,'2025-10-01 10:00',55000,'paid'),
(2,1,'2025-10-03 14:30',100000,'paid'),
(3,1,'2025-10-03 14:30',100000,'paid'),
(4,2,'2025-10-01 11:00',19999,'new'),
(5,2,'2025-10-02 12:00',20000,'canceled'),
(6,3,'2025-10-01 09:00',90000,'paid'),
(7,3,'2025-10-02 15:00',150050,'paid'),
(8,4,'2025-10-03 10:30',30000,'paid'),
(9,4,'2025-10-04 10:30',30000,'new'),
(10,6,'2025-09-29 12:35',18000,'paid'),
(11,6,'2025-10-03 11:00',8500,'canceled');
