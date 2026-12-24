CREATE TABLE orders(order_id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL, created_at TEXT NOT NULL, amount_kopecks INTEGER NOT NULL, status TEXT NOT NULL);

INSERT INTO orders VALUES
(1,10,'2025-11-01 10:00',5000,'paid'),
(5,10,'2025-11-02 10:00',5000,'paid'),
(9,10,'2025-11-03 10:00',5000,'paid'),
(2,20,'2025-11-01 11:00',99999,'canceled'),
(3,30,'2025-11-01 12:00',12000,'paid'),
(4,30,'2025-11-02 12:00',20000,'new');
