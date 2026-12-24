SELECT client_id, SUM(amount_kopecks) AS total FROM orders GROUP BY client_id HAVING SUM(amount_kopecks)>=30000 ORDER BY total DESC, client_id;
