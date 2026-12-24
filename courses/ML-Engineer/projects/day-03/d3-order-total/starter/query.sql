SELECT c.client_id, COUNT(*) AS n, COALESCE(SUM(o.amount_kopecks),0) AS total
FROM clients c LEFT JOIN orders o ON o.client_id=c.client_id
GROUP BY c.client_id ORDER BY c.client_id;
