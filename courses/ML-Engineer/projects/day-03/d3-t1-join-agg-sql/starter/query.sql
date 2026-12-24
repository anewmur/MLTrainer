SELECT c.client_id,
       COUNT(o.order_id) AS n_orders,
       COALESCE(SUM(CASE WHEN o.status = 'paid' THEN o.amount_kopecks ELSE 0 END), 0) AS paid_sum,
       COUNT(d.device_id) AS n_devices
FROM clients AS c
LEFT JOIN orders AS o ON o.client_id = c.client_id
LEFT JOIN devices AS d ON d.owner_id = c.client_id
GROUP BY c.client_id
ORDER BY c.client_id;
