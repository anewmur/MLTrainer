SELECT reading_id, measured_at, value
FROM readings
WHERE device_id = 10
  AND measured_at BETWEEN '2025-10-01 00:00' AND '2025-10-02 00:00'
ORDER BY measured_at, reading_id;
