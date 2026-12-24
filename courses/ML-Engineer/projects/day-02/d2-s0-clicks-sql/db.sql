CREATE TABLE clients(client_id INTEGER PRIMARY KEY,name TEXT NOT NULL,city TEXT NOT NULL);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY,client_id INTEGER NOT NULL,created_at TEXT NOT NULL,amount_kopecks INTEGER NOT NULL,status TEXT NOT NULL);

INSERT INTO clients VALUES
(1,'Ирина','SPb'),
(2,'Лев','Perm'),
(3,'Григорий','SPb'),
(4,'Вера','Kazan'),
(5,'Сергей','SPb'),
(6,'Валерия','Kazan');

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
