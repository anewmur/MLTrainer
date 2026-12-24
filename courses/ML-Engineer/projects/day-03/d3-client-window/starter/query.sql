SELECT order_id, SUM(amount_kopecks) OVER () AS total FROM orders ORDER BY order_id;
