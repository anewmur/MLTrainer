SELECT c.client_id, c.name, o.order_id FROM clients AS c INNER JOIN orders AS o ON c.client_id=o.client_id ORDER BY c.client_id, o.order_id;
