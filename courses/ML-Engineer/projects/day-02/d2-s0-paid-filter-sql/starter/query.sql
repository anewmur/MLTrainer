SELECT c.client_id, o.order_id FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id WHERE o.status='paid' ORDER BY c.client_id,o.order_id;
