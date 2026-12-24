CREATE TABLE predictions(prediction_id INTEGER PRIMARY KEY, sku TEXT NOT NULL, pred_day INTEGER NOT NULL);
CREATE TABLE prices(price_id INTEGER PRIMARY KEY, sku TEXT NOT NULL, event_day INTEGER NOT NULL, available_day INTEGER NOT NULL, price REAL NOT NULL);

INSERT INTO predictions VALUES
(10,'X',100),
(11,'X',105),
(12,'Y',100);

INSERT INTO prices VALUES
(1,'X',90,90,10.0),
(2,'X',95,95,20.0),
(3,'X',95,98,25.0),
(4,'X',99,102,30.0),
(5,'Y',69,70,40.0),
(6,'Y',100,100,45.0);
INSERT INTO predictions VALUES(13,'Z',100),(14,'W',100); INSERT INTO prices VALUES(7,'Z',70,100,6.0),(8,'Z',69,69,5.0);
