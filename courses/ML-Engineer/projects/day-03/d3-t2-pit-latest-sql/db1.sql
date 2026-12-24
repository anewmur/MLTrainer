CREATE TABLE predictions(prediction_id INTEGER PRIMARY KEY, sku TEXT NOT NULL, pred_day INTEGER NOT NULL);
CREATE TABLE prices(price_id INTEGER PRIMARY KEY, sku TEXT NOT NULL, event_day INTEGER NOT NULL, available_day INTEGER NOT NULL, price REAL NOT NULL);

INSERT INTO predictions VALUES
(1,'A',10),
(2,'A',12),
(3,'B',50),
(4,'C',40);

INSERT INTO prices VALUES
(1,'A',8,8,100.0),
(2,'A',9,11,120.0),
(3,'A',10,10,130.0),
(4,'B',19,20,50.0),
(5,'B',20,50,60.0),
(6,'B',49,51,70.0),
(7,'C',5,5,99.0);
