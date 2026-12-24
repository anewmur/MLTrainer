SELECT client_id FROM clients WHERE client_id NOT IN (SELECT owner_id FROM devices) ORDER BY client_id;
