SELECT c.client_id, COUNT(*) AS n_orders FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id GROUP BY c.client_id ORDER BY c.client_id;
