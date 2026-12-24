CREATE TABLE orders(order_id INTEGER PRIMARY KEY,client_id INTEGER NOT NULL,created_at TEXT NOT NULL,amount_kopecks INTEGER NOT NULL,status TEXT NOT NULL);

INSERT INTO orders VALUES
(1,1,'2025-11-01 09:00',1000,'paid'),
(2,2,'2025-11-01 18:00',2000,'paid'),
(3,1,'2025-11-02 10:00',5000,'canceled'),
(4,3,'2025-11-03 12:00',4000,'paid'),
(5,1,'2025-11-08 15:00',6000,'paid'),
(6,2,'2025-11-09 16:00',1500,'paid');
