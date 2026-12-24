CREATE TABLE orders(order_id INTEGER PRIMARY KEY,client_id INTEGER NOT NULL,created_at TEXT NOT NULL,amount_kopecks INTEGER NOT NULL,status TEXT NOT NULL);

INSERT INTO orders VALUES
(10,7,'2025-11-01 08:00',1000,'paid'),
(12,7,'2025-11-01 08:00',2500,'new'),
(11,7,'2025-11-01 08:00',1500,'canceled'),
(20,8,'2025-11-05 09:00',4000,'canceled'),
(30,9,'2025-11-02 10:00',7000,'paid'),
(29,9,'2025-11-03 10:00',3000,'paid');
