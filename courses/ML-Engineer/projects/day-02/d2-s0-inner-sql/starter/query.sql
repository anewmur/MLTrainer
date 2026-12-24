SELECT d.device_id, c.name FROM devices AS d INNER JOIN clients AS c ON c.client_id=d.device_id ORDER BY d.device_id;
