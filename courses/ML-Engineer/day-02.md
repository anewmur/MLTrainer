---
id: data-02
order: 2
title: День 2 · SQL, временные окна, ETL/ELT и большие файлы в pandas
skills: [sql_analytics, point_in_time_features, etl_elt_pandas]
livecoding_default: 5
planned_minutes: 270
---
# Занятие 2. SQL, временные окна, ETL/ELT и большие файлы в pandas

Три прогноза после одного соединения превращаются в семь строк. После второго запроса строк снова три, но у модели появляются сведения из будущего. В этом занятии ты проверишь обе ошибки на одних и тех же данных. Время в примерах задано целыми днями, SQL выполняется в SQLite.

## Livecoding

**Два указателя · 30 минут.** В банке выбери Two Pointers. Начни с двух задач на отсортированном массиве. Остальные три позиции используй для переноса приёма на данные. Если задания нет в банке, ниже есть вход и контрольный результат для самостоятельной трассировки.

| № | Задача | Вход | Результат для самопроверки |
|---|---|---|---|
| 1 | Квадраты по порядку. Сравнивай модули на краях и заполняй ответ справа | `[-4,-1,2]` | `[1,4,16]` |
| 2 | Самый вместительный резервуар. Максимизируй расстояние между стенками, умноженное на меньшую высоту | `[1,8,6,2,5,4,8,3,7]` | `49` |
| 3 | Слей два потока по времени, сохрани повторы | `[1,4,4]` и `[2,4]` | `[1,2,4,4,4]` |
| 4 | Для каждого прогноза найди последний день события строго раньше него | события `[2,5,8]`, прогнозы `[2,6,8,9]` | `[None,5,5,8]` |
| 5 | Для каждого правого края t посчитай события в `[t−3,t)` | события `[1,2,2,5]`, края `[2,4,5,6]` | `[1,3,2,1]` |

В пятой задаче проведи две черты в отсортированном списке. Первая стоит перед первым событием с датой не меньше `t−3`, вторая — перед первым событием с датой не меньше `t`. Расстояние между чертами даёт ответ. При переходе от дня 4 к дню 5 обе двойки остаются внутри, пятёрка ещё снаружи. Если края идут по возрастанию, каждый указатель пройдёт список один раз.

## Повторение и контроль

**15 минут.** Открой ошибки занятия `python-01`. Повтори задания, которые тренажёр назначил на сегодня. Если доступен отложенный контроль, сначала пройди его без подсказок. Когда контроль ещё закрыт, для разминки достаточно двух проверок.

- Вчера ты использовал `groupby().transform("mean")`. Если у отдела пять сотрудников, сколько строк вернут `agg("mean")` и `transform("mean")`? Проверь на примере с зарплатами в теме 1.
- У двух пациентов по одной записи. Какой результат вернёт общий `shift(1)` во второй строке? Сравни с `groupby("patient").shift(1)`. В задаче 1.3 к границе между людьми добавится совпадение времён.

## Основной блок

### Тема 1. Продвинутый SQL и оконные функции

#### 1.1. Сколько строк должно остаться после JOIN

В [задаче Ads и Events из Data Science Interviews](https://github.com/alexeygrigorev/data-science-interviews/blob/master/technical.md) у одного объявления бывает много событий. Для нашей версии выделим клики и покупки в две истории. Нужна одна строка на объявление с двумя числами. У объявления A два клика и три покупки. По какому полю можно узнать, какая покупка последовала за конкретным кликом? В таблицах есть только идентификатор объявления. Каждому клику подходят все три покупки.

```sql
WITH ads(ad) AS (VALUES ('A'), ('B')),
     clicks(ad, cid) AS (VALUES ('A', 1), ('A', 2)),
     orders(ad, oid) AS (VALUES ('A', 7), ('A', 8), ('A', 9))
SELECT a.ad, COUNT(*) AS rows_out,
       COUNT(c.cid) AS n_clicks, COUNT(o.oid) AS n_orders
FROM ads AS a
LEFT JOIN clicks AS c ON c.ad = a.ad
LEFT JOIN orders AS o ON o.ad = a.ad
GROUP BY a.ad ORDER BY a.ad;
```

~~~ml
kind: image
id: d2-fig-1
src: assets/day-02/join.svg
alt: "Два клика объявления A соединяются с каждой из трёх покупок. У B нет совпадений, но остаётся строка с NULL."
caption: "Два независимых соединения по ad. Проследи путь одного клика через обе таблицы."
~~~

~~~ml
kind: task
id: d2-t1-join-predict
skill: sql_analytics
type: predict
difficulty: 2
prompt: "Предскажи результат. У A появился третий клик. Покупок по-прежнему три. У B по-прежнему нет событий. Сколько строк будет после обоих LEFT JOIN до GROUP BY? Введи одно число."
expected: '10'
explanation: "У A теперь 3 × 3 = 9 пар. LEFT JOIN сохраняет ещё одну строку B с пустыми полями. Итого 10."
~~~

В исходном запросе получаются `A, 6, 6, 6` и `B, 1, 0, 0`. Для A повторяются идентификаторы. У B оператор `COUNT(*)` учитывает сохранённую строку, а `COUNT(c.cid)` пропускает `NULL`. Для подсчёта событий выбирай столбец, который у настоящего события всегда заполнен. См. [SQLite, count(X) и count(*)](https://www.sqlite.org/lang_aggfunc.html).

**Исправление.** Сначала сверни каждую историю до одной строки на ключ. В следующем запросе `WITH` именует промежуточные таблицы (CTE). Проверка результата — `A, 2, 3` и `B, 0, 0`. Если считать выручку, складывай суммы покупок в `o`. Приём `SUM(DISTINCT amount)` потеряет одну из двух разных покупок одинаковой стоимости.

```sql
WITH ads(ad) AS (VALUES ('A'), ('B')),
     clicks(ad, cid) AS (VALUES ('A', 1), ('A', 2)),
     orders(ad, oid) AS (VALUES ('A', 7), ('A', 8), ('A', 9)),
     c AS (SELECT ad, COUNT(*) AS nc FROM clicks GROUP BY ad),
     o AS (SELECT ad, COUNT(*) AS no FROM orders GROUP BY ad)
SELECT a.ad, COALESCE(c.nc, 0), COALESCE(o.no, 0)
FROM ads AS a LEFT JOIN c ON a.ad = c.ad
LEFT JOIN o ON a.ad = o.ad ORDER BY a.ad;
```

#### 1.2. Где ставить условие отбора

В [PostgreSQL §7.2.1.1](https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-JOIN) сравниваются таблицы `t1` и `t2`. Воспроизведи опыт в SQLite. У второй строки есть совпадение по ключу, но значение не подходит. У третьей вообще нет пары.

```sql
WITH t1(num) AS (VALUES (1),(2),(3)),
     t2(num,val) AS (VALUES (1,'xxx'),(2,'yyy'))
SELECT t1.num, t2.val
FROM t1 LEFT JOIN t2 ON t1.num = t2.num AND t2.val = 'xxx'
ORDER BY t1.num;
```

| Куда поместили `t2.val = 'xxx'` | Строки результата |
|---|---|
| В `ON` | `(1,xxx), (2,NULL), (3,NULL)` |
| В `WHERE` после соединения только по ключу | `(1,xxx)` |
| В `WHERE` с добавлением `OR t2.num IS NULL` | `(1,xxx), (3,NULL)` |

Почему третье решение потеряло двойку? Совпадение по ключу уже нашлось, поэтому строку с пустой правой частью для неё не создавали. Затем фильтр отбросил `yyy`.

**Ловушка исключений.** В [таблице истинности SQLite для IN и NOT IN](https://www.sqlite.org/lang_expr.html#the_in_and_not_in_operators) найди случай, когда совпадения нет, но справа встречается `NULL`. Запрос `SELECT 3 NOT IN (1, NULL);` возвращает `NULL`. Фильтр `WHERE` пропустит только истину. Если ключи слева заполнены и нужно исключать лишь совпадающие ключи, используй проверку существования.

```sql
WITH ids(k) AS (VALUES (1),(3)), banned(k) AS (VALUES (1),(NULL))
SELECT i.k FROM ids AS i
WHERE NOT EXISTS (SELECT 1 FROM banned AS b WHERE b.k = i.k);
```

Результат — `3`. Если слева разрешены пропуски, отдельно реши, какие из них сохранять.

#### Тест 1.1. Диагностика соединения

~~~ml
kind: task
id: d2-t1-join-multi
skill: sql_analytics
type: multi
difficulty: 2
prompt: "Уникальные ключи клиентов слева заполнены. Справа находятся платежи с непустым payment_id. Требуется сохранить клиентов без успешных платежей. Отметь все верные утверждения."
options:
- id: '0'
  text: "Статус платежа можно ограничить в ON левого соединения."
- id: '1'
  text: "COUNT(*) всегда равен числу успешных платежей клиента."
- id: '2'
  text: "После фильтра по статусу в ON можно считать COUNT(payment_id) по клиенту, если других соединений нет."
- id: '3'
  text: "Один NULL в таблице исключений никогда не влияет на NOT IN."
correct: ['0', '2']
explanation: "Условие в ON оставляет клиента, а COUNT по непустому идентификатору учитывает только реальные совпадения. COUNT(*) даёт 1 даже без совпадений. NULL в списке исключений может превратить результат NOT IN в неизвестное значение."
~~~

#### 1.3. Раздел, порядок и рамка окна

В [PostgreSQL §3.5](https://www.postgresql.org/docs/current/tutorial-window.html) зарплата сотрудника сравнивается со средней по его отделу. Возьмём пять строк отдела разработки из примера. После `GROUP BY depname` от них останется одна средняя. С оконной функцией сотрудник сохраняет свою строку, как при `transform` в pandas.

```sql
WITH empsalary(depname, empno, salary) AS (
  VALUES ('develop',8,6000), ('develop',10,5200), ('develop',11,5200),
         ('develop',9,4500), ('develop',7,4200)
)
SELECT empno, salary, AVG(salary) OVER (PARTITION BY depname) AS mean_pay,
       ROW_NUMBER() OVER (PARTITION BY depname ORDER BY salary DESC, empno) AS pos,
       RANK() OVER w AS r, DENSE_RANK() OVER w AS dr
FROM empsalary
WINDOW w AS (PARTITION BY depname ORDER BY salary DESC)
ORDER BY salary DESC, empno;
```

| empno | salary | mean_pay | pos | r | dr |
|---:|---:|---:|---:|---:|---:|
| 8 | 6000 | 5020 | 1 | 1 | 1 |
| 10 | 5200 | 5020 | 2 | 2 | 2 |
| 11 | 5200 | 5020 | 3 | 2 | 2 |
| 9 | 4500 | 5020 | 4 | 4 | 3 |
| 7 | 4200 | 5020 | 5 | 5 | 4 |

Столбец `pos` различает людей с одинаковой зарплатой по `empno`. Для `r` и `dr` важен только размер зарплаты. Две строки с 5200 образуют одну группу равных значений (peers). После неё `RANK` пропускает третью позицию, `DENSE_RANK` продолжает с третьей. Добавив `empno` в общее окно `w`, ты разрушишь равенство.

#### Тест 1.2. Смысл ранга

~~~ml
kind: task
id: d2-t1-rank-single
skill: sql_analytics
type: single
difficulty: 1
prompt: "Нужно получить всех сотрудников с двумя самыми высокими различными уровнями оплаты в каждом отделе. В одном отделе зарплаты равны 9, 9, 8, 7. Что оставить во внешнем запросе?"
options:
- id: '0'
  text: "ROW_NUMBER по убыванию зарплаты и номеру сотрудника, затем pos <= 2."
- id: '1'
  text: "RANK по убыванию зарплаты, затем r <= 2."
- id: '2'
  text: "DENSE_RANK по убыванию зарплаты, затем dr <= 2."
- id: '3'
  text: "DENSE_RANK по убыванию зарплаты и уникальному empno, затем dr <= 2."
correct: ['2']
explanation: "Для 9, 9, 8, 7 плотные ранги равны 1, 1, 2, 3. Обычный RANK даст 1, 1, 3, 4. Для фильтрации вычисли ранг в CTE."
~~~

#### 1.4. Три способа отмерить окно

[SQLite §2.2.1–2.2.3](https://www.sqlite.org/windowfunctions.html#frame_specifications) предлагает сначала выбрать единицу отсчёта, затем границы и исключения. Для дней `1, 2, 2, 7` посмотри на последнюю строку с днём 7.

| Рамка от `1 PRECEDING` до `CURRENT ROW` | Что отсчитываем | Дни в рамке |
|---|---|---|
| `ROWS`, порядок по дню и id | Одна предыдущая строка и текущая | 2, 7 |
| `GROUPS`, порядок по дню | Одна предыдущая группа равных ключей и текущая группа | 2, 2, 7 |
| `RANGE`, порядок по целому дню | Значения от 6 до 7 включительно | 7 |

Для числового смещения `RANGE` SQLite требует одно выражение в `ORDER BY`. Преобразуй дату в число через `julianday(day)` или используй целый номер дня. Для накопления с начала раздела задай `UNBOUNDED PRECEDING`. При наличии оконной сортировки стандартная рамка SQLite заканчивается последней строкой текущей группы равных ключей.

```sql
WITH e(id, t, x) AS (VALUES (1,1,10),(2,2,20),(3,2,30))
SELECT id, t, x,
       SUM(x) OVER (ORDER BY t,id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS s_rows,
       SUM(x) OVER (ORDER BY t RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS s_range
FROM e ORDER BY t,id;
```

~~~ml
kind: image
id: d2-fig-2
src: assets/day-02/frames.svg
alt: "Для значений 10, 20, 30 в моменты 1, 2, 2 накопление ROWS даёт 10, 30, 60. RANGE даёт 10, 60, 60."
caption: "Выделены слагаемые для id = 2. Слева порядок внутри дня задаёт id, справа обе строки дня 2 равноправны."
~~~

~~~ml
kind: task
id: d2-t1-frame-predict
skill: sql_analytics
type: predict
difficulty: 2
prompt: "Предскажи результат. В запрос добавили (4,2,40). Каково теперь s_range в строке id = 2? Введи целое число."
expected: '100'
explanation: "У всех трёх строк дня 2 одна правая граница. Добавляется и новая строка, поэтому 10 + 20 + 30 + 40 = 100. Значение s_rows у id = 2 осталось 30."
~~~

Для суммы только по более ранним дням к рамке `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` можно дописать `EXCLUDE GROUP`. Он удалит всю группу текущего дня. `EXCLUDE CURRENT ROW` удалит только текущую строку, `EXCLUDE TIES` оставит текущую и исключит остальных равных, `EXCLUDE NO OTHERS` сохранит всех.

**Соседние строки.** `LAG(x)` читает предыдущее значение внутри раздела, `LEAD(x)` — следующее. В SQLite обе функции игнорируют рамку. Даже узкая рамка не защитит признак с `LEAD` от чтения будущего. Порядок задаётся внутри `OVER`, внешняя сортировка только упорядочивает готовый результат.

#### Тест 1.3. Рамки и соседи

~~~ml
kind: task
id: d2-t1-window-multi
skill: sql_analytics
type: multi
difficulty: 2
prompt: "По одному клиенту есть строки за дни 1, 2, 2, 7. Отметь все верные утверждения для SQLite."
options:
- id: '0'
  text: "В день 7 рамка GROUPS BETWEEN 1 PRECEDING AND CURRENT ROW при ORDER BY day охватывает три строки."
- id: '1'
  text: "ROWS BETWEEN 2 PRECEDING AND CURRENT ROW всегда охватывает ровно три календарных дня."
- id: '2'
  text: "При ORDER BY day рамка RANGE BETWEEN 2 PRECEDING AND CURRENT ROW в день 7 охватывает только день 7."
- id: '3'
  text: "Рамка до CURRENT ROW заставляет LEAD вернуть NULL для каждой строки."
- id: '4'
  text: "Внешнего ORDER BY day, id достаточно, чтобы разрешить ничью внутри LAG с ORDER BY day."
correct: ['0', '2']
explanation: "GROUPS считает группы по ключу сортировки. RANGE со смещением измеряет расстояние по числовому ключу. LEAD читает следующую строку раздела независимо от рамки. Внешний ORDER BY не задаёт порядок внутри окна."
~~~

#### 1.5. Как проверить работу индекса

В [SQLite Query Planning §1.1–1.6](https://www.sqlite.org/queryplanner.html) на примере `FruitsForSale` сравнивают поиск по сорту фрукта и штату с поиском по составному индексу. Перенеси тот же порядок ключей на журнал событий. Сначала фиксируем пациента, затем просматриваем диапазон дат внутри его истории.

```sql
CREATE TABLE visits(patient TEXT, day INTEGER, cost INTEGER);
EXPLAIN QUERY PLAN
SELECT cost FROM visits WHERE patient='A' AND day>=70 AND day<100;

CREATE INDEX ix_visit ON visits(patient, day);
EXPLAIN QUERY PLAN
SELECT cost FROM visits WHERE patient='A' AND day>=70 AND day<100;
```

Типичный план до индекса — `SCAN visits`. После — `SEARCH visits USING INDEX ix_visit (patient=? AND day>? AND day<?)`. [Руководство по EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html#table_and_index_scans) различает обход всех записей и поиск подмножества. `SCAN` возможен и при обходе индекса. Текст плана зависит от версии, данных и статистики. Сравни, какие ограничения задействованы, затем измерь время на характерном объёме. Для запроса только по дате у этого индекса отсутствует условие на первый ключ.

#### Тест 1.4. Чтение плана

~~~ml
kind: task
id: d2-t1-plan-single
skill: sql_analytics
type: single
difficulty: 2
prompt: "План содержит SEARCH visits USING INDEX ix_visit (patient=? AND day>? AND day<?). Какой вывод можно сделать из этой строки?"
options:
- id: '0'
  text: "Запрос всегда быстрее любого полного просмотра."
- id: '1'
  text: "Для поиска используется равенство по пациенту и диапазон по дню."
- id: '2'
  text: "Движок прочитал ровно одну строку."
- id: '3'
  text: "Все запрошенные поля обязательно находятся в индексе."
correct: ['1']
explanation: "План показывает способ доступа. Чтобы получить cost, может понадобиться чтение таблицы. Время выполнения и число возвращённых записей из этой строки неизвестны."
~~~

#### Задача 1.1. Какая версия объявления последняя

В [Duplicate Job Listings](https://datalemur.com/questions/duplicate-job-listings) нужно обнаружить повторы объявлений. В этой адаптации у каждой записи уже есть бизнес-ключ. Остаётся выбрать целую строку конкретной версии. Результат `MAX(ts)` сам по себе не определяет, какой текст взять при совпадении времён.

~~~ml
kind: task
id: d2-t1-dedup-code
skill: sql_analytics
type: code
difficulty: 2
prompt: |
  Исправь SQL в latest(rows). Строка входа — [job, ts, rev, title]. Числа ts и rev целые. Поля job и title — строки. Ключ (job, ts, rev) уникален. Оставь по одной версии на job с максимальным ts, при равенстве — максимальным rev. Верни список [job, title] по возрастанию job. Вход не отсортирован.
  Пример для одного job: версия (8, 1) новее (7, 9).
starter: |
  from contextlib import closing
  import sqlite3

  def latest(rows):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE posts(job TEXT, ts INTEGER, rev INTEGER, title TEXT)")
          db.executemany("INSERT INTO posts VALUES (?,?,?,?)", rows)
          query = """
          SELECT job, title FROM posts ORDER BY job
          """
          return [list(row) for row in db.execute(query)]
solution: |
  from contextlib import closing
  import sqlite3

  def latest(rows):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE posts(job TEXT, ts INTEGER, rev INTEGER, title TEXT)")
          db.executemany("INSERT INTO posts VALUES (?,?,?,?)", rows)
          query = """
          WITH versions AS (
            SELECT job, title, ROW_NUMBER() OVER (
              PARTITION BY job ORDER BY ts DESC, rev DESC
            ) AS rn FROM posts
          )
          SELECT job, title FROM versions WHERE rn=1 ORDER BY job
          """
          return [list(row) for row in db.execute(query)]
check:
  kind: calls
  function: latest
  cases:
  - calls:
    - args: [[["b", 5, 1, "X"], ["a", 8, 1, "Y"], ["a", 7, 9, "Z"], ["b", 5, 2, "W"]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [["a", "Y"], ["b", "W"]]}
  - calls:
    - args: [[["a", 3, 5, "v5"], ["a", 3, 2, "v2"]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [["a", "v5"]]}
  - calls:
    - args: [[["z", 1, 1, "old"], ["z", 3, 1, "new"], ["a", 5, 1, "new"]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [["a", "new"], ["z", "new"]]}
  - calls:
    - args: [[]]
      save: res
    - args: [[["x", 1, 2, "a"], ["x", 1, 1, "b"]]]
      save: again
    assertions:
    - {op: eq, left: res, value: []}
    - {op: eq, left: again, value: [["x", "a"]]}
hints:
- "Нумеруй версии заново для каждого job."
- "Вынеси ROW_NUMBER в CTE, чтобы отфильтровать его снаружи."
explanation: "У заглушки несколько строк на ключ. Внутри CTE сначала сортируем версии по времени и только затем по номеру ревизии. Во внешнем запросе отбираем rn = 1. Независимые MAX(ts) и MAX(rev) могут составить пару, которой никогда не существовало."
~~~

#### Задача 1.2. Три дня или три записи

В [Tweets’ Rolling Averages](https://datalemur.com/questions/rolling-average-tweets) по пользователю вычисляют среднее за три дня. Изменим одно допущение. В нашей ленте есть пропуски. За дни 1, 2 и 7 записаны значения 4, 8 и 9. У дня 7 две предыдущие записи существуют, но обе лежат вне последних трёх дней.

~~~ml
kind: task
id: d2-t1-rolling-code
skill: sql_analytics
type: code
difficulty: 2
prompt: "Исправь rolling(rows) в SQLite. На входе [uid, day, x], uid — строка, day и x — целые числа. Для пары (uid, day) есть не более одной строки. Для каждого имеющегося дня d найди среднее по наблюдениям в [d−2, d]. Пропущенные дни в знаменатель не входят. Округли SQLite ROUND до двух знаков. Верни [uid, day, среднее] по uid и day."
starter: |
  from contextlib import closing
  import sqlite3

  def rolling(rows):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE daily(uid TEXT, day INTEGER, x INTEGER)")
          db.executemany("INSERT INTO daily VALUES (?,?,?)", rows)
          query = """
          SELECT uid, day, ROUND(AVG(x) OVER (
            PARTITION BY uid ORDER BY day
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
          ), 2)
          FROM daily ORDER BY uid, day
          """
          return [list(row) for row in db.execute(query)]
solution: |
  from contextlib import closing
  import sqlite3

  def rolling(rows):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE daily(uid TEXT, day INTEGER, x INTEGER)")
          db.executemany("INSERT INTO daily VALUES (?,?,?)", rows)
          query = """
          SELECT uid, day, ROUND(AVG(x) OVER (
            PARTITION BY uid ORDER BY day
            RANGE BETWEEN 2 PRECEDING AND CURRENT ROW
          ), 2)
          FROM daily ORDER BY uid, day
          """
          return [list(row) for row in db.execute(query)]
check:
  kind: calls
  function: rolling
  cases:
  - calls:
    - args: [[["u", 7, 9], ["u", 1, 4], ["u", 2, 8], ["v", 2, 100]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [["u", 1, 4], ["u", 2, 6], ["u", 7, 9], ["v", 2, 100]]}
  - calls:
    - args: [[["a", 1, 4], ["a", 3, 8], ["a", 4, 10]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [["a", 1, 4], ["a", 3, 6], ["a", 4, 9]]}
  - calls:
    - args: [[["a", 0, 1], ["a", 1, 1], ["a", 2, 2], ["a", 6, 0]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [["a", 0, 1], ["a", 1, 1], ["a", 2, 1.33], ["a", 6, 0]]}
  - calls:
    - args: [[]]
      save: res
    - args: [[["x", 1, 7], ["x", 5, 4]]]
      save: again
    assertions:
    - {op: eq, left: res, value: []}
    - {op: eq, left: again, value: [["x", 1, 7], ["x", 5, 4]]}
hints:
- "Границу нужно измерить в единицах day."
explanation: "ROWS выбирает записи независимо от расстояния между ними. RANGE по номеру дня оставляет только наблюдения в календарном интервале. При значениях 4, 8, 9 в дни 1, 2, 7 последнее среднее равно 9, а не 7."
~~~

#### Задача 1.3. Один журнал в SQLite и pandas

В [pandas GroupBy.shift](https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.core.groupby.DataFrameGroupBy.shift.html) сдвиг на единицу оставляет первую строку каждой группы без предшественника. Если две записи пришли в одну секунду, обе реализации должны восстановить один порядок. В этой задаче `seq` — реальный номер поступления в пределах секунды. Случайный UUID такого смысла не имеет.

При восстановлении последовательности операций номер поступления полезен. При прогнозе **на начало секунды** ни одна из операций этой секунды ещё не известна. Это различие понадобится в теме 2.

~~~ml
kind: task
id: d2-t1-lag-shift-code
skill: sql_analytics
type: code
difficulty: 3
prompt: |
  Исправь compare_lags(rows). Вход — [uid, ts, seq, x]. Идентификатор uid — строка, ts и seq — целые числа. Ключ (uid, ts, seq) уникален, x — целое от 0 до 1000000. Верни два списка предыдущих x в порядке uid, ts, seq. Первый рассчитай через LAG в SQLite, второй через groupby и shift в pandas. Первое значение каждого пользователя — None. Порядок входа произвольный.
  Убери чтение будущего и разреши ничьи в обеих реализациях. Запасную ветвь для среды без pandas оставь без изменений. В базовом образе проверяется SQL и контрольная трассировка. Для проверки самой ветви pandas нужен образ с pandas.
starter: |
  import sqlite3
  from contextlib import closing

  def compare_lags(rows):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE e(uid TEXT, ts INTEGER, seq INTEGER, x INTEGER)")
          db.executemany("INSERT INTO e VALUES (?,?,?,?)", rows)
          sql = [r[0] for r in db.execute("""
              SELECT LEAD(x) OVER (PARTITION BY uid ORDER BY ts)
              FROM e ORDER BY uid, ts, seq
          """)]
      try:
          import pandas as pd
      except ModuleNotFoundError as err:
          if err.name != "pandas":
              raise
          # В базовом образе нет pandas. Контрольная трассировка по ключам.
          previous, local = {}, []
          for u, t, s, x in sorted(rows, key=lambda r: r[:3]):
              local.append(previous.get(u))
              previous[u] = x
          return [sql, local]
      df = pd.DataFrame(rows, columns=["uid", "ts", "seq", "x"])
      df = df.sort_values(['uid', 'ts'])
      prev = df.groupby("uid")["x"].shift(-1)
      return [sql, [None if pd.isna(v) else int(v) for v in prev]]
solution: |
  import sqlite3
  from contextlib import closing

  def compare_lags(rows):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE e(uid TEXT, ts INTEGER, seq INTEGER, x INTEGER)")
          db.executemany("INSERT INTO e VALUES (?,?,?,?)", rows)
          sql = [r[0] for r in db.execute("""
              SELECT LAG(x) OVER (PARTITION BY uid ORDER BY ts, seq)
              FROM e ORDER BY uid, ts, seq
          """)]
      try:
          import pandas as pd
      except ModuleNotFoundError as err:
          if err.name != "pandas":
              raise
          # В базовом образе нет pandas. Контрольная трассировка по ключам.
          previous, local = {}, []
          for u, t, s, x in sorted(rows, key=lambda r: r[:3]):
              local.append(previous.get(u))
              previous[u] = x
          return [sql, local]
      df = pd.DataFrame(rows, columns=["uid", "ts", "seq", "x"])
      df = df.sort_values(['uid', 'ts', 'seq'])
      prev = df.groupby("uid")["x"].shift(1)
      return [sql, [None if pd.isna(v) else int(v) for v in prev]]
check:
  kind: calls
  function: compare_lags
  cases:
  - calls:
    - args: [[["B", 1, 1, 99], ["A", 2, 2, 30], ["A", 1, 1, 10], ["A", 2, 1, 20]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [[null, 10, 20, null], [null, 10, 20, null]]}
  - calls:
    - args: [[["A", 2, 3, 7], ["A", 2, 1, 0], ["A", 2, 2, 8]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [[null, 0, 8], [null, 0, 8]]}
  - calls:
    - args: [[["B", 2, 1, 6], ["A", 1, 1, 4], ["B", 1, 1, 5], ["A", 2, 1, 7]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [[null, 4, null, 5], [null, 4, null, 5]]}
  - calls:
    - args: [[]]
      save: res
    - args: [[["X", 1, 1, 1], ["X", 2, 1, 2]]]
      save: again
    assertions:
    - {op: eq, left: res, value: [[], []]}
    - {op: eq, left: again, value: [[null, 1], [null, 1]]}
hints:
- "Проследи, откуда берётся значение в первой строке группы."
- "Задай один и тот же порядок до вычисления обеих колонок."
explanation: "На последовательности 10, 20, 30 сдвиг −1 и LEAD подставляют 20, 30, None. Это будущие значения. Нужны None, 10, 20. Внутри каждой группы упорядочь по ts и seq перед сдвигом на +1. Сортировка готового результата SQL не меняет выбор соседа внутри OVER."
~~~

#### Источники

- PostgreSQL. [§3.5 Window Functions](https://www.postgresql.org/docs/current/tutorial-window.html) — пример `empsalary`. [§7.2.1.1 Joined Tables](https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-JOIN) — сравнение `ON` и `WHERE`.
- SQLite. [Window Functions, §§2.2.1–2.2.3 и 3](https://www.sqlite.org/windowfunctions.html), [Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html), [IN и NOT IN](https://www.sqlite.org/lang_expr.html#the_in_and_not_in_operators).
- SQLite. [Query Planning, §§1.1–1.6](https://www.sqlite.org/queryplanner.html), [EXPLAIN QUERY PLAN, §1.1](https://www.sqlite.org/eqp.html#table_and_index_scans).
- pandas 2.2. [DataFrameGroupBy.shift](https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.core.groupby.DataFrameGroupBy.shift.html).
- Банки задач. [Alexey Grigorev, Data Science Interviews — Technical](https://github.com/alexeygrigorev/data-science-interviews/blob/master/technical.md), DataLemur — [Duplicate Job Listings](https://datalemur.com/questions/duplicate-job-listings) и [Tweets’ Rolling Averages](https://datalemur.com/questions/rolling-average-tweets). Условия адаптированы под SQLite, совпадающие метки времени и разреженный календарь.

### Тема 2. Временные окна и Point-in-Time джойны

#### 2.1. Что было известно в момент прогноза

Открой историю пациента 12 марта. В ней есть процедура от 5 марта. Можно ли использовать её в прогнозе, который система выпустила 10 марта? Сравни два журнала.

| День | Журнал процедур | Журнал поступления данных |
|---|---|---|
| 2 марта | Процедура A | Запись A доступна |
| 5 марта | Процедура B | Записи B ещё нет |
| 10 марта | Прогноз | Видна только A |
| 12 марта | — | Запись B доступна |

[Feast, Point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins) начинает поиск с временной метки **каждой строки прогноза**. Допустимая давность значения (TTL) отсчитывается от этой метки. Если предыдущее значение слишком старое, совпадения нет. Когда один пациент получает два прогноза, у него две разные точки отсчёта.

[Azure ML, Offline feature retrieval](https://learn.microsoft.com/en-us/azure/machine-learning/offline-retrieval-point-in-time-join-concepts?view=azureml-api-2) добавляет задержку источника. В примере с наблюдениями `L0` и `L1` к моменту прогноза самые свежие значения ещё не поступили. При фиксированной задержке границы поиска задаются как `[t − temporal_join_lookback, t − source_delay]`. Для `t = 100`, глубины 30 и задержки 2 это дни 70–98 включительно.

В наших задачах задержка меняется от строки к строке. Поэтому проверяем фактическое время готовности каждой записи. `event_time` обозначает момент события, `ingestion_time` — попадание в хранилище, `available_time` — момент, с которого запись мог прочитать сервис. Если после загрузки требовался расчёт признака, последние две даты могут различаться.

**Договорённость о границах.** Время `t₀` обозначает `prediction_time`. В историю входят события из `[t₀−30, t₀)`, доступные к `t₀` включительно. Исход ищем в `(t₀, t₀+30]`. Событие ровно в `t₀` не принадлежит ни одному окну. Так определено это упражнение. При переносе на другой проект проверь, что означает метка времени в его журнале.

~~~ml
kind: image
id: d2-fig-3
src: assets/day-02/pit.svg
alt: "Окно истории от дня 70 включительно до 100 исключительно. A произошло в 80 и доступно в 81, B произошло в 95 и доступно в 102. Прогноз в день 100, исход в 118."
caption: "Кружок обозначает событие, квадрат — первую доступность. Маркер прогноза одновременно пересекает две шкалы времени."
~~~

~~~ml
kind: task
id: d2-t2-timeline-predict
skill: point_in_time_features
type: predict
difficulty: 1
prompt: "Предскажи результат. В день 103 повторяем прогноз для пациента с рисунка. Сколько процедур A и B теперь попадёт в историю за 30 дней? Введи одно число."
expected: '2'
explanation: "Новая левая граница — 73. Дни 80 и 95 входят в окно, записи доступны с дней 81 и 102. Получаем 2. В день 100 была видна только A."
~~~

#### Тест 2.1. Исторический срез

Для одного пациента нужно восстановить число процедур за 30 дней до прогноза в день 100. У каждой строки первая дата — событие, вторая — готовность.

~~~ml
kind: task
id: d2-t2-pit-single
skill: point_in_time_features
type: single
difficulty: 2
prompt: "Какая пара (event_time, available_time) проходит одновременно все ограничения для прогноза в день 100 и окна в 30 дней?"
options:
- id: '0'
  text: "(99, 101)"
- id: '1'
  text: "(100, 100)"
- id: '2'
  text: "(70, 100)"
- id: '3'
  text: "(69, 70)"
correct: ['2']
explanation: "Начало окна 70 включено. Доступность ровно в 100 разрешена. Пара (99, 101) ещё невидима, (100, 100) лежит на исключённой границе, а (69, 70) уже слишком стара."
~~~

#### 2.2. Три операции над одной историей

| Что нужно получить | Откуда брать строки | Что вернуть, когда совпадений нет |
|---|---|---|
| Последнее известное значение | Допустимая история, сортировка от нового к старому | `NULL` при отсутствии значения |
| Число процедур за 30 дней | Все допустимые события в прошлом окне | `0` при полной истории |
| Событие в следующие 30 дней | Журнал исходов в будущем окне, известный на дату разметки | `0` только при полном наблюдении, иначе `NULL` |

**Операция 1. Последнее известное значение.** В [задаче LeetCode 1164](https://leetcode.com/problems/product-price-at-a-given-date/) восстанавливают цену на дату изменения. Упростим справочник до одного товара и добавим задержку публикации. Цена 100 установлена в день 8 и сразу опубликована. Цена 120 действует с дня 9, но видна только с дня 11. В день 10 по журналу доступна цена 100. Если сначала выбрать день 9, а потом исключить запоздавшую запись, получим пустое значение и потеряем пригодную цену.

```sql
WITH prices(event_day, ready, price, rev) AS (
  VALUES (8,8,100,1), (9,11,120,2)
)
SELECT price FROM prices
WHERE event_day >= 10-30 AND event_day < 10 AND ready <= 10
ORDER BY event_day DESC, rev DESC LIMIT 1;
```

Сначала ограничиваем **кандидатов**, затем выбираем последнюю строку. Для нескольких прогнозов порядок задаётся внутри каждого `prediction_id`. При исправлениях одного события храни версии и выбирай последнюю доступную версию каждого `event_id` перед подсчётом. Иначе две публикации одной процедуры превратятся в две процедуры.

**Тот же поиск в pandas.** В [примере merge_asof](https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.merge_asof.html) сделке сопоставляют котировку той же бумаги. Возьмём две сделки MSFT и три котировки из документации. Время дано в миллисекундах от 13:30:00. Здесь время котировки совпадает с временем её доступности.

```python
import pandas as pd

trades = pd.DataFrame({"ticker": ["MSFT", "MSFT"], "ms": [23, 38]})
quotes = pd.DataFrame({
    "ticker": ["MSFT"] * 3, "ms": [23, 30, 41],
    "bid": [51.95, 51.97, 51.99]
})
result = pd.merge_asof(
    trades.sort_values("ms"), quotes.sort_values("ms"),
    on="ms", by="ticker", direction="backward",
    allow_exact_matches=False, tolerance=10
)
print(result["bid"].tolist())
```

Получится `[nan, 51.97]`. На отметке 23 точное совпадение запрещено. На отметке 38 ближайшая прошедшая котировка имеет время 30, разница 8 укладывается в допуск 10. Значение с отметки 41 ближе, но оно в будущем.

| Параметр | Как проверить на этом примере |
|---|---|
| `by` | Добавь котировку GOOG в 37 мс. Она не должна изменить результат для MSFT |
| `direction` | С `nearest` в 38 мс появится котировка из 41 мс |
| `allow_exact_matches` | С `True` первая сделка получит 51.95 |
| `tolerance` | При допуске 7 вторая сделка потеряет совпадение |

Обе таблицы сортируют по ключу времени по возрастанию по всей таблице. Сортировка сначала по тикеру, а затем по времени может вернуть часы назад на границе тикеров. У `merge_asof` одна ось поиска. При разных моментах события и готовности простой поиск по `event_time` с последующим удалением опозданий воспроизводит ошибку из примера с ценой.

**Операция 2. Агрегат за предшествующие 30 дней.** Для каждой строки прогноза нужны все подходящие процедуры. Временные ограничения ставь в `ON`. Считай непустой идентификатор события. Пример с двумя прогнозами одного пациента показывает, почему группировка по пациенту недостаточна.

```sql
WITH p(pid, patient, t0) AS (VALUES (1,'A',10),(2,'A',12),(3,'B',13)),
     e(eid, patient, t, ready) AS (
       VALUES (71,'A',8,8),(72,'A',9,11),(73,'A',10,10)
     )
SELECT p.pid, COUNT(e.eid) AS n30
FROM p LEFT JOIN e ON e.patient = p.patient
  AND e.t >= p.t0 - 30 AND e.t < p.t0 AND e.ready <= p.t0
GROUP BY p.pid ORDER BY p.pid;
```

| Прогноз | Допустимые события | n30 |
|---|---|---:|
| A в день 10 | 71. Запись 72 опаздывает, 73 произошла на границе | 1 |
| A в день 12 | 71, 72, 73 | 3 |
| B в день 13 | Нет событий, строка прогноза сохранена | 0 |

`MAX(e.t)` даст день последнего допустимого события. Для значения измерения в этот день нужен выбор строки. `MAX(e.value)` вернул бы самое большое измерение за период.

**Операция 3. Целевая переменная за следующие 30 дней.** Для прогноза в день 100 исход ищем в дни 101–130. На дату сборки датасета проверь, до какого дня для пациента достоверно зарегистрированы исходы. Ниже `observed_until` уже учитывает конец наблюдения и задержку отчётности. `hit` — дата первого зарегистрированного исхода строго после прогноза, известного на дату сборки, либо `NULL`.

```sql
WITH followup(id,t0,observed_until,hit) AS (
  VALUES ('A',100,120,NULL), ('B',100,120,118),
         ('C',100,130,NULL), ('D',100,130,130)
)
SELECT id, CASE
  WHEN hit > t0 AND hit <= t0+30 AND hit <= observed_until THEN 1
  WHEN observed_until >= t0+30 THEN 0
  ELSE NULL END AS y30
FROM followup ORDER BY id;
```

Результат — `A: NULL`, `B: 1`, `C: 0`, `D: 1`. Для B факт события уже установлен. Для A отсутствие записи к дню 120 не говорит, что случится в оставшиеся десять дней.

В [scikit-survival, Understanding Predictions](https://scikit-survival.readthedocs.io/en/stable/user_guide/understanding_predictions.html) пациент A выбывает из наблюдения, а у B регистрируют событие. Перенесём эту схему на горизонт 30 дней. Короткая линия без события означает правое цензурирование (right-censoring). Мы знаем, сколько времени пациент оставался под наблюдением без события, но не знаем дальнейшего исхода.

~~~ml
kind: image
id: d2-fig-4
src: assets/day-02/censoring.svg
alt: "А наблюдался 20 дней без исхода. У B событие на 18-й день. C наблюдался 30 дней без события. D испытал событие ровно на 30-й день."
caption: "Отсчёт от прогноза. Вертикальная черта завершает наблюдение без события, ромб отмечает подтверждённый исход."
~~~

~~~ml
kind: task
id: d2-t2-censor-predict
skill: point_in_time_features
type: predict
difficulty: 2
prompt: "Предскажи результат. Аналитик пересчитал таргет с горизонтом 19 дней для тех же четырёх пациентов. Сколько теперь достоверных нулей? Введи одно число."
expected: '3'
explanation: "У A, C и D наблюдение покрывает день 19 без более раннего события. У B событие уже было на 18-й день. Получаем три нуля и одну единицу."
~~~

**Известная метка и включение в когорту — два решения.** Если взять из свежих прогнозов только уже случившиеся положительные исходы, в последних датах окажется завышенная доля единиц. Для обычной проверки бинарного классификатора на зрелой когорте сначала зафиксируй даты прогнозов с полным календарным горизонтом и надёжную дату закрытия источника, затем проверь индивидуальную полноту наблюдения. При систематическом выбывании пациентов отдельно изучи смещение отбора.

#### Тест 2.2. Что можно считать отрицательным исходом

~~~ml
kind: task
id: d2-t2-censoring-multi
skill: point_in_time_features
type: multi
difficulty: 2
prompt: "Прогноз сделан в день 40, исход ищем в (40, 70]. Наблюдение непрерывно до указанной границы. Какие выводы о метке достоверны?"
options:
- id: '0'
  text: "Событий нет до дня 58, затем пациент выбыл. Метка равна 0."
- id: '1'
  text: "Событие зафиксировано в день 70. Метка равна 1."
- id: '2'
  text: "Известен исход в день 55, после дня 56 наблюдения нет. Для вопроса о наличии события уже известна единица."
- id: '3'
  text: "Единственное событие было в день 40, наблюдение полное до дня 70. Метка равна 0."
- id: '4'
  text: "Событий не было до дня 69 включительно. Этого хватает для нуля."
correct: ['1', '2', '3']
explanation: "Для нуля необходимо проследить весь горизонт. Исход в день 70 входит в окно. Исход в день 40 исключён. При наблюдении только до 58-го дня и отсутствии события метка неизвестна."
~~~

#### Задача 2.1. Историческая выборка без утечек

Используй три прогноза из операции 2. Если соединять по одному пациенту, до агрегации выйдет `2 × 3 + 1 = 7` строк. После правильного расчёта нужны три строки. Проверяй и их содержание. Даже ошибочный запрос после `GROUP BY` способен вернуть правильное количество строк.

~~~ml
kind: task
id: d2-t2-pit-code
skill: point_in_time_features
type: code
difficulty: 3
prompt: |
  Исправь pit_features(predictions, events). Прогнозы — [prediction_id, patient_id, prediction_time], события — [patient_id, event_time, available_time]. Дни и prediction_id целые, patient_id — строка, prediction_id уникален. Каждая строка событий — отдельная процедура, даже при совпадении времён.
  Верни по одному [prediction_id, count_30d, last_event_time] в порядке возрастания prediction_id. Условия: t0−30 <= event_time < t0 и available_time <= t0 для того же пациента. Нет истории — верни 0 и None. Сохрани несколько прогнозов одного пациента.
starter: |
  from contextlib import closing
  import sqlite3

  def pit_features(predictions, events):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE p(pid INTEGER PRIMARY KEY, uid TEXT, t0 INTEGER)")
          db.execute("CREATE TABLE e(uid TEXT, t INTEGER NOT NULL, ready INTEGER)")
          db.executemany("INSERT INTO p VALUES (?,?,?)", predictions)
          db.executemany("INSERT INTO e VALUES (?,?,?)", events)
          sql = """
          SELECT p.pid, COUNT(*), MAX(e.t)
          FROM p LEFT JOIN e ON p.uid=e.uid
            AND e.t <= p.t0
          GROUP BY p.pid ORDER BY p.pid
          """
          return [list(row) for row in db.execute(sql)]
solution: |
  from contextlib import closing
  import sqlite3

  def pit_features(predictions, events):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute("CREATE TABLE p(pid INTEGER PRIMARY KEY, uid TEXT, t0 INTEGER)")
          db.execute("CREATE TABLE e(uid TEXT, t INTEGER NOT NULL, ready INTEGER)")
          db.executemany("INSERT INTO p VALUES (?,?,?)", predictions)
          db.executemany("INSERT INTO e VALUES (?,?,?)", events)
          sql = """
          SELECT p.pid, COUNT(e.t), MAX(e.t)
          FROM p LEFT JOIN e ON p.uid=e.uid
            AND e.t >= p.t0-30 AND e.t < p.t0 AND e.ready <= p.t0
          GROUP BY p.pid ORDER BY p.pid
          """
          return [list(row) for row in db.execute(sql)]
check:
  kind: calls
  function: pit_features
  cases:
  - calls:
    - args: [[[1, "A", 10], [2, "A", 12], [3, "B", 13]], [["A", 8, 8], ["A", 9, 11], ["A", 10, 10]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [[1, 1, 8], [2, 3, 10], [3, 0, null]]}
  - calls:
    - args: [[[5, "Z", 50], [2, "X", 50]], [["X", 19, 20], ["X", 20, 50], ["X", 50, 50], ["X", 49, 51], ["X", 51, 51]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [[2, 1, 20], [5, 0, null]]}
  - calls:
    - args: [[[8, "U", 90], [3, "U", 90]], [["U", 89, 89], ["U", 89, 90], ["U", 89, 91], ["V", 80, 80]]]
      save: res
    assertions:
    - {op: eq, left: res, value: [[3, 2, 89], [8, 2, 89]]}
  - calls:
    - args: [[[4, "a", 5]], []]
      save: res
    assertions:
    - {op: eq, left: res, value: [[4, 0, null]]}
  - calls:
    - args: [[], [["a", 1, 1]]]
      save: res
    - args: [[[1, "X", 9]], []]
      save: again
    assertions:
    - {op: eq, left: res, value: []}
    - {op: eq, left: again, value: [[1, 0, null]]}
hints:
- "Фильтруй пары внутри ON. Единица наблюдения — prediction_id."
- "Выбери столбец правой таблицы, который заполнен для каждой реальной процедуры."
explanation: "Заглушка пропускает задержки, включает день прогноза, не отсекает старую историю и считает строку без совпадений. В ON задаём обе границы и время готовности. COUNT(e.t) пропускает NULL, MAX(e.t) для пустой истории даёт None. Для первого прогноза A доступен только день 8, для второго последним становится 10."
~~~

#### Задача 2.2. Ревью обучающей выборки

В [sklearn, Common pitfalls — Data leakage](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage) показан опыт с отбором признаков до разделения данных. Даже случайные признаки могут выглядеть полезными, когда отбор видел ответы на тесте. В следующем примере проверь два момента времени — когда формируется строка признаков и когда оцениваются параметры преобразования.

~~~ml
kind: task
id: d2-t2-leak-review
skill: point_in_time_features
type: review
difficulty: 3
prompt: |
  Для каждого прогноза нужна последняя опубликованная цена за 30 дней строго до t0. В prices по товару уникальны event_time, каждая цена имеет available_time. В p есть уникальный pid, sku, t0, hit (первый день исхода после t0 или пропуск), observed_until (последний полностью наблюдаемый день). hit известен только по фактически наблюдавшимся исходам. Прогнозы теста начинаются в день 100. Обучение использует данные, закрытые к концу дня 99. Для оценки выбрана зрелая когорта с полным наблюдением.
  Найди ошибки в построении признака, целевой переменной, разбиении и масштабировании. Предложи исправления и один контрпример, на котором простой фильтр после merge_asof теряет доступную цену.
starter: |
  import pandas as pd
  from sklearn.preprocessing import StandardScaler

  def prepare(p, prices):
      df = pd.merge_asof(
          p.sort_values("t0"), prices.sort_values("event_time"),
          left_on="t0", right_on="event_time", by="sku",
          direction="nearest"
      )
      df["y"] = (df["hit"].notna() & (df["hit"] <= df["t0"] + 30)).astype(int)
      df["z"] = StandardScaler().fit_transform(df[["price"]]).ravel()
      return df[df.t0 < 100], df[df.t0 >= 100]
rubric:
- id: past
  points: 25
  full: "Для каждого pid и sku ограничивает event_time диапазоном [t0−30,t0), исключает будущие и точные совпадения и выбирает максимальный допустимый event_time."
  half: "Замечает риск nearest, но пропускает границу окна или точное совпадение."
  critical: true
- id: ready
  points: 25
  full: "Проверяет available_time <= t0 до выбора строки, приводит контрпример с запоздавшей ценой и старой доступной, сохраняет pid без истории."
  half: "Упоминает задержку без корректного порядка фильтрации и выбора."
  critical: true
- id: target
  points: 20
  full: "Описывает окно (t0,t0+30], пропуск незрелого исхода и правило полного наблюдения для выбранной когорты."
  half: "Замечает ложные нули, но не задаёт правило зрелости."
  critical: true
- id: cutoff
  points: 15
  full: "Оставляет в обучении только прогнозы с t0+30 <= 99 и полным наблюдением, тест начинает с t0 >= 100 и проверяет зрелость отдельно."
  half: "Разделяет по времени, но пропускает пересечение горизонта обучения с тестом."
  critical: true
- id: fit
  points: 15
  full: "Обучает параметры заполнения пропусков и масштабирования только на train, на test применяет сохранённые преобразования."
  half: "Обнаруживает общий fit, но не указывает порядок исправления."
  critical: true
reference: |
  Для каждого pid ограничиваю строки того же sku по t0−30 <= event_time < t0 и available_time <= t0, затем выбираю самую позднюю. Сохраняю pid без истории с пропуском. При t0=10 цена дня 9 доступна с 11, цена дня 8 доступна с 8. Удалив позднюю запись после выбора дня 9, потеряю цену дня 8.
  Событие ищу в (t0,t0+30]. Неполное наблюдение без события не даёт нуля. Для заданной когорты требую observed_until >= t0+30. В обучении дополнительно t0+30 <= 99, то есть t0 <= 69. Тест начинается со 100 и требует своего закрытого горизонта. После разделения обучаю SimpleImputer и StandardScaler в Pipeline на train, вызываю transform на test.
explanation: "Ограничь кандидатов для каждого pid до выбора цены. Проверь давность, готовность и строгое прошлое. Зафиксируй зрелую когорту и календарную границу обучения. Даже правильно обученный Pipeline не исправит цену, взятую из будущего."
~~~

#### Источники

- Feast. [Point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins) — временные метки строк, поиск назад и TTL.
- Microsoft Azure ML. [Offline feature retrieval using a point-in-time join](https://learn.microsoft.com/en-us/azure/machine-learning/offline-retrieval-point-in-time-join-concepts?view=azureml-api-2) — `source_delay` и `temporal_join_lookback`. В упражнении переменная задержка задана отдельным полем готовности.
- pandas 2.2. [merge_asof](https://pandas.pydata.org/pandas-docs/version/2.2/reference/api/pandas.merge_asof.html) — параметры и пример сделок с котировками.
- scikit-survival. [Understanding Predictions in Survival Analysis](https://scikit-survival.readthedocs.io/en/stable/user_guide/understanding_predictions.html) — рисунок о наблюдении пациентов. Здесь он адаптирован для бинарной метки на фиксированном горизонте.
- scikit-learn. [Common pitfalls and recommended practices — Data leakage](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage) — порядок разбиения и обучения преобразований.
- Банк задач LeetCode. [1164. Product Price at a Given Date](https://leetcode.com/problems/product-price-at-a-given-date/) — восстановление цены на дату. Ограничения на доступность и разбор утечки добавлены для задачи подготовки выборки.

### Тема 3. ETL vs ELT, идемпотентность и большие файлы в pandas

#### ETL vs ELT

ETL и ELT различаются местом, где выполняются преобразования. В ETL данные сначала извлекаются, преобразуются и только потом загружаются в целевое хранилище. В ELT данные сначала загружаются в хранилище «как есть», а преобразования выполняются уже внутри него. Microsoft Architecture Center описывает ETL как классический подход для реляционных хранилищ и отмечает, что ELT чаще применяется в облачных аналитических платформах, где вычисления можно переносить ближе к данным.

Для ML-пайплайна важны не только сами преобразования, но и свойства загрузки: повторный запуск не должен создавать дубли, а сбой посередине не должен оставлять частично применённое состояние. Здесь помогают идемпотентность и транзакционная атомарность.

#### Идемпотентность и атомарность

Идемпотентная задача при повторном запуске с теми же входными данными даёт тот же результат. В Apache Airflow Best Practices для этого рекомендуются UPSERT, перезапись партиции за дату и проектирование задач так, чтобы их можно было безопасно перезапускать. Атомарность — другое свойство: транзакция либо применяется целиком, либо откатывается целиком. В PostgreSQL Transactions это выражается через `BEGIN`, `COMMIT` и `ROLLBACK`.

Идемпотентность не заменяет атомарность. Задача может быть идемпотентной, но не атомарной: например, загрузка пишет партицию частями, и после сбоя остаётся половина данных. Повторный запуск с перезаписью партиции исправит результат, но промежуточное состояние всё равно было неконсистентным. И наоборот, транзакция может быть атомарной, но не идемпотентной: повторный `INSERT` без ключа конфликта создаст дубли, хотя каждая попытка будет атомарной.

~~~ml
kind: image
id: d2-fig-5
src: assets/day-02/idempotency.svg
alt: "Схема сравнения идемпотентной и атомарной загрузки при повторном запуске и сбое посередине"
caption: "Идемпотентная загрузка не создаёт дублей при повторе; атомарная транзакция откатывает частично применённые изменения"
~~~

~~~ml
kind: task
id: d2-t3-idempotency-predict
skill: etl_elt_pandas
type: predict
prompt: "Что произойдёт с данными партиции при повторном запуске задачи, которая делает partition overwrite за дату?"
expected: "дублей не будет"
explanation: "Перезапись партиции заменяет её содержимое целиком, поэтому повторный запуск не добавляет дубли."
hints:
  - "Сравните partition overwrite и append."
  - "Речь о повторном запуске за ту же дату."
difficulty: 1
~~~

#### Большие файлы в pandas

pandas «Scaling to large datasets» рекомендует для больших CSV:
- `usecols` — читать только нужные колонки;
- `dtype` и `category` — уменьшать память и заранее задавать типы;
- `chunksize` — читать файл чанками и агрегировать потоково.

Для неаддитивных метрик нельзя усреднять средние по чанкам. Нужно копить числитель и знаменатель: `sum` и `count`, а затем делить итоговую сумму на итоговый count. Это особенно важно для средних, долей и других отношений. Для контроля памяти используйте `memory_usage(deep=True)`, потому что обычный `memory_usage()` может не учитывать объектные строки и категории.

При соединении таблиц используйте `merge(validate=...)`, чтобы явно проверить ожидаемую кардинальность: `one_to_one`, `one_to_many`, `many_to_one` или `many_to_many`. Это помогает вовремя заметить размножение строк.

~~~ml
kind: image
id: d2-fig-6
src: assets/day-02/ram-chunks.svg
alt: "График потребления RAM при чтении CSV чанками: накопление списка чанков и потоковая агрегация"
caption: "Накопление всех чанков в список растёт с размером файла; потоковая агрегация держит память ограниченной"
~~~

~~~ml
kind: task
id: d2-t3-ram-predict
skill: etl_elt_pandas
type: predict
prompt: "Что показывает график RAM при потоковой агрегации чанков по сравнению с накоплением списка чанков?"
expected: "память остаётся ограниченной"
explanation: "При потоковой агрегации каждый чанк обрабатывается и освобождается, поэтому память не растёт пропорционально размеру файла."
hints:
  - "Смотрите на линию после каждого чанка."
  - "Накопление списка чанков — это O(размер файла)."
difficulty: 1
~~~

#### Parquet и колоночное хранение

Apache Parquet Concepts & File Format описывает колоночное хранение, row groups и column pruning. Если CSV хранит строки целиком, то Parquet позволяет читать только нужные колонки: при выборе 2 из 10 колонок реально читаются только эти 2 колонки. Row groups помогают читать данные блоками и эффективнее распараллеливать обработку.

~~~ml
kind: image
id: d2-fig-7
src: assets/day-02/parquet.svg
alt: "CSV и Parquet: при чтении 2 из 10 колонок Parquet читает только выбранные колонки"
caption: "Колоночное хранение и column pruning: CSV читает все колонки, Parquet — только нужные"
~~~

~~~ml
kind: task
id: d2-t3-parquet-predict
skill: etl_elt_pandas
type: predict
prompt: "Сколько колонок реально прочитает Parquet при выборе 2 из 10 колонок?"
expected: "2"
explanation: "За счёт колоночного хранения и column pruning Parquet читает только выбранные колонки."
hints:
  - "CSV пришлось бы читать все 10."
  - "Parquet поддерживает column pruning."
difficulty: 1
~~~

#### Сквозное задание 2: «50 ГБ CSV на 16 ГБ RAM»

В функции ниже четыре дефекта:
1. все чанки накапливаются в список;
2. читаются лишние колонки, хотя передан `usecols`;
3. среднее считается как среднее от средних по чанкам — на учебных данных это даёт 52.5 вместо правильных 36.67;
4. mutable default аргумент `acc={}` сохраняет состояние между вызовами.

Исправьте функцию так, чтобы она потоково копила `sum` и `count` по группам, читала только `usecols` и не зависела от предыдущих вызовов.

~~~ml
kind: task
id: d2-t3-chunked-code
explanation: "Потоковая обработка не хранит все чанки в памяти, читает только нужные колонки из usecols, накапливает sum и count (а не средние по чанкам) и создаёт новый словарь-аккумулятор на каждом вызове вместо mutable default."
skill: etl_elt_pandas
type: code
prompt: "Исправьте aggregate_large_csv: уберите накопление чанков, учитывайте usecols, считайте среднее через sum и count, уберите mutable default acc. Функция получает список CSV-чанков и возвращает словарь group -> среднее, округлённое до 2 знаков."
hints:
  - "Для каждого чанка читайте pd.read_csv(io.StringIO(text), usecols=usecols)."
  - "Копите суммы и количества по группам, а не средние по чанкам."
difficulty: 3
starter: |
  def aggregate_large_csv(chunk_texts, group_col, value_col, usecols=None, acc={}):
      import io
      import pandas as pd
      chunks = []
      for text in chunk_texts:
          chunks.append(pd.read_csv(io.StringIO(text)))
      means = []
      for chunk in chunks:
          means.append(chunk.groupby(group_col)[value_col].mean())
      result = pd.concat(means, axis=1).mean(axis=1).to_dict()
      for k, v in result.items():
          acc[k] = round(float(v), 2)
      return acc
solution: |
  def aggregate_large_csv(chunk_texts, group_col, value_col, usecols=None, acc=None):
      import io
      import pandas as pd
      sums = {}
      counts = {}
      for text in chunk_texts:
          df = pd.read_csv(io.StringIO(text), usecols=usecols)
          g = df.groupby(group_col)[value_col].agg(["sum", "count"])
          for key, row in g.iterrows():
              sums[key] = sums.get(key, 0.0) + float(row["sum"])
              counts[key] = counts.get(key, 0) + int(row["count"])
      return {k: round(sums[k] / counts[k], 2) for k in sums}
check:
  kind: calls
  function: aggregate_large_csv
  cases:
    - calls:
        - args:
            - ["grp,val,noise\nA,100,x\n", "grp,val,noise\nA,5,y\nA,5,z\n"]
            - "grp"
            - "val"
            - ["grp", "val"]
          save: res
      assertions:
        - {op: eq, left: res, value: {"A": 36.67}}
    - calls:
        - args:
            - ["grp,val\nB,5\nB,10\n"]
            - "grp"
            - "val"
            - ["grp", "val"]
          save: res
      assertions:
        - {op: eq, left: res, value: {"B": 7.5}}
~~~

#### Источники

- Microsoft Architecture Center — ETL/ELT: https://learn.microsoft.com/en-us/azure/architecture/data-guide/relational-data/etl
- Apache Airflow Best Practices: https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html
- PostgreSQL Transactions: https://www.postgresql.org/docs/current/tutorial-transactions.html
- pandas Scaling to large datasets: https://pandas.pydata.org/docs/user_guide/scale.html
- pandas merge(validate=...): https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html
- Apache Parquet Concepts & File Format: https://parquet.apache.org/docs/concepts/

## Закрепление

### Итоговый тест

~~~ml
kind: task
id: d2-final-test-sql
skill: sql_analytics
type: single
prompt: "Какая функция SQL позволяет пронумеровать строки внутри группы без схлопывания строк?"
options:
  - {id: "0", text: "GROUP BY"}
  - {id: "1", text: "ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)"}
  - {id: "2", text: "HAVING"}
  - {id: "3", text: "DISTINCT ON"}
correct: ["1"]
explanation: "Оконная функция ROW_NUMBER() нумерует строки внутри партиции и не схлопывает строки, в отличие от GROUP BY."
difficulty: 1
~~~

~~~ml
kind: task
id: d2-final-test-pit
skill: point_in_time_features
type: multi
prompt: "Выберите все условия корректного Point-in-Time join для признаков."
options:
  - {id: "0", text: "Признак доступен не позже времени события"}
  - {id: "1", text: "Для события берётся последний доступный признак до его времени"}
  - {id: "2", text: "Можно брать будущие значения, если они ближе по времени"}
  - {id: "3", text: "JOIN не должен размножать строки события"}
correct: ["0", "1", "3"]
explanation: "PIT-join ограничивает признаки временем события, выбирает последний доступный срез и не размножает строки."
difficulty: 2
~~~

~~~ml
kind: task
id: d2-final-test-etl
skill: etl_elt_pandas
type: single
prompt: "Что делает загрузку идемпотентной при повторном запуске за ту же дату?"
options:
  - {id: "0", text: "append всех строк без ключа"}
  - {id: "1", text: "partition overwrite или UPSERT по ключу"}
  - {id: "2", text: "ROLLBACK после успешного COMMIT"}
  - {id: "3", text: "чтение только usecols"}
correct: ["1"]
explanation: "Повторный запуск не создаёт дубли, если партиция перезаписывается целиком или строки обновляются через UPSERT по ключу."
difficulty: 1
~~~

### Итоговая задача

В промышленном ML-пайплайне шесть дефектов: нет PIT-ограничения; JOIN размножает строки; цензурированные объекты помечены 0; StandardScaler обучен до train/test split; ColumnTransformer обучен до split; повторная загрузка создаёт дубли. Исправьте функцию так, чтобы она возвращала проверяемые числа.

~~~ml
kind: task
id: d2-final-pit-pipeline
explanation: "Корректный пайплайн выбирает последний признак с available_time <= prediction_time без размножения строк, исключает цензурированные объекты (не заменяя их на 0), обучает параметры скейлера строго на train-сплите и обеспечивает идемпотентную загрузку без дублей."
skill: point_in_time_features
type: code
prompt: "Исправьте fix_pipeline: сделайте PIT-join без размножения строк, не помечайте цензурированные объекты нулём, считайте scaler_mean только по train, а число строк после двух загрузок — идемпотентно. Верните dict с ключами rows, target_share, scaler_mean, rows_after_two_loads."
hints:
  - "Для каждого события выбирайте последний признак с feature_time <= event_time без размножения строк."
  - "Цензурированные объекты исключайте из target_share (не превращайте в 0), а для идемпотентной загрузки считайте уникальные ключи (entity_id, feature_time)."
difficulty: 3
starter: |
  def fix_pipeline(events, features, load_batches):
      joined = []
      for e in events:
          for f in features:
              if f["entity_id"] == e["entity_id"]:
                  joined.append({
                      "entity_id": e["entity_id"],
                      "event_time": e["event_time"],
                      "target": 0 if e.get("censored") else e["target"],
                      "censored": bool(e.get("censored")),
                      "x1": f["x1"],
                      "x2": f["x2"],
                  })
      rows = len(joined)
      target_share = round(sum(r["target"] for r in joined) / rows, 4) if rows else 0.0
      scaler_mean = round(sum(r["x1"] for r in joined) / rows, 4) if rows else 0.0
      rows_after_two_loads = 2 * sum(len(b) for b in load_batches)
      return {
          "rows": rows,
          "target_share": target_share,
          "scaler_mean": scaler_mean,
          "rows_after_two_loads": rows_after_two_loads,
      }
solution: |
  def fix_pipeline(events, features, load_batches):
      by_entity = {}
      for f in sorted(features, key=lambda r: (r["entity_id"], r["feature_time"])):
          by_entity.setdefault(f["entity_id"], []).append(f)

      joined = []
      for e in sorted(events, key=lambda r: (r["event_time"], r["entity_id"])):
          chosen = None
          for f in by_entity.get(e["entity_id"], []):
              if f["feature_time"] <= e["event_time"]:
                  if chosen is None or f["feature_time"] > chosen["feature_time"]:
                      chosen = f
          if chosen is None:
              continue
          joined.append({
              "entity_id": e["entity_id"],
              "event_time": e["event_time"],
              "target": None if e.get("censored") else e["target"],
              "censored": bool(e.get("censored")),
              "x1": chosen["x1"],
              "x2": chosen["x2"],
          })

      rows = len(joined)
      noncens = [r for r in joined if not r["censored"]]
      target_share = (
          round(sum(1 for r in noncens if r["target"] == 1) / len(noncens), 4)
          if noncens else 0.0
      )

      ordered = sorted(joined, key=lambda r: (r["event_time"], r["entity_id"]))
      n = len(ordered)
      train_n = max(1, n // 2) if n else 0
      train = ordered[:train_n]
      scaler_mean = (
          round(sum(r["x1"] for r in train) / len(train), 4)
          if train else 0.0
      )

      keys = set()
      for batch in load_batches:
          for row in batch:
              keys.add((row["entity_id"], row["feature_time"]))
      rows_after_two_loads = len(keys)

      return {
          "rows": rows,
          "target_share": target_share,
          "scaler_mean": scaler_mean,
          "rows_after_two_loads": rows_after_two_loads,
      }
check:
  kind: calls
  function: fix_pipeline
  cases:
    - calls:
        - args:
            - [
                {entity_id: "A", event_time: 10, target: 1, censored: false},
                {entity_id: "A", event_time: 20, target: 0, censored: false},
                {entity_id: "B", event_time: 15, target: 0, censored: true}
              ]
            - [
                {entity_id: "A", feature_time: 5, x1: 0, x2: 0},
                {entity_id: "A", feature_time: 15, x1: 10, x2: 1},
                {entity_id: "A", feature_time: 25, x1: 100, x2: 2},
                {entity_id: "B", feature_time: 10, x1: 20, x2: 3},
                {entity_id: "B", feature_time: 20, x1: 30, x2: 4}
              ]
            - [
                [{entity_id: "A", feature_time: 5, x1: 0, x2: 0}, {entity_id: "A", feature_time: 15, x1: 10, x2: 1}],
                [{entity_id: "B", feature_time: 10, x1: 20, x2: 3}]
              ]
          save: res
      assertions:
        - {op: eq, left: res, value: {"rows": 3, "target_share": 0.5, "scaler_mean": 0.0, "rows_after_two_loads": 3}}
    - calls:
        - args:
            - [
                {entity_id: "C", event_time: 5, target: 1, censored: false},
                {entity_id: "D", event_time: 1, target: 0, censored: true}
              ]
            - [
                {entity_id: "C", feature_time: 5, x1: 4, x2: 0},
                {entity_id: "C", feature_time: 10, x1: 100, x2: 1}
              ]
            - [
                [{entity_id: "C", feature_time: 5, x1: 4, x2: 0}],
                [{entity_id: "C", feature_time: 5, x1: 4, x2: 0}, {entity_id: "D", feature_time: 1, x1: 7, x2: 0}]
              ]
          save: res
      assertions:
        - {op: eq, left: res, value: {"rows": 1, "target_share": 1.0, "scaler_mean": 4.0, "rows_after_two_loads": 2}}
~~~

## Банк контроля

~~~ml
kind: task
id: d2-ctrl-sql-code
explanation: "Запрос группирует заказы по customer, фильтрует группы через HAVING SUM(amount) >= min_total и сортирует результат по сумме по убыванию, а при равенстве — по имени по возрастанию."
skill: sql_analytics
type: code
pool: control
prompt: "Реализуйте top_customers(orders, min_total): orders — список пар [customer, amount]. Верните список customer с суммой amount >= min_total, отсортированный по сумме по убыванию, затем по имени. Используйте sqlite3 in-memory."
difficulty: 2
starter: |
  def top_customers(orders, min_total):
      return [o[0] for o in orders if o[1] >= min_total]
solution: |
  def top_customers(orders, min_total):
      import sqlite3
      con = sqlite3.connect(":memory:")
      con.execute("create table orders(customer text, amount real)")
      con.executemany("insert into orders values (?, ?)", orders)
      rows = con.execute(
          "select customer, sum(amount) as s from orders group by customer having s >= ? order by s desc, customer",
          (min_total,),
      ).fetchall()
      return [r[0] for r in rows]
check:
  kind: calls
  function: top_customers
  cases:
    - calls:
        - args:
            - [["a", 10], ["a", 5], ["b", 20]]
            - 15
          save: res
      assertions:
        - {op: eq, left: res, value: ["b", "a"]}
    - calls:
        - args:
            - [["a", 10], ["a", 5], ["b", 20]]
            - 100
          save: res
      assertions:
        - {op: eq, left: res, value: []}
~~~

~~~ml
kind: task
id: d2-ctrl-sql-predict
skill: sql_analytics
type: predict
pool: control
prompt: "Что выведет SQLite-запрос: SELECT grp, COUNT(*) FROM t GROUP BY grp HAVING COUNT(*) > 1; для строк (1,A,10), (2,A,10), (3,B,5)? Формат ответа: grp|count."
expected: "A|2"
explanation: "После GROUP BY только группа A имеет COUNT(*) = 2, поэтому выводится A|2."
difficulty: 1
~~~

~~~ml
kind: task
id: d2-ctrl-pit-code
explanation: "Для каждого события отбираются признаки той же сущности с feature_time <= event_time и берётся ровно один последний по времени (или None, если подходящих нет), что исключает утечку и размножение строк."
skill: point_in_time_features
type: code
pool: control
prompt: "Реализуйте join_pit(events, features): для каждого события верните [event_id, feature_time] последнего признака той же entity с feature_time <= event_time. Если признака нет, верните [event_id, None]. Строки событий не размножайте."
difficulty: 2
starter: |
  def join_pit(events, features):
      out = []
      for e in events:
          cand = [f for f in features if f["entity_id"] == e["entity_id"]]
          if cand:
              best = max(cand, key=lambda f: f["feature_time"])
              out.append([e["id"], best["feature_time"]])
          else:
              out.append([e["id"], None])
      return out
solution: |
  def join_pit(events, features):
      out = []
      for e in events:
          cand = [
              f for f in features
              if f["entity_id"] == e["entity_id"] and f["feature_time"] <= e["time"]
          ]
          if cand:
              best = max(cand, key=lambda f: f["feature_time"])
              out.append([e["id"], best["feature_time"]])
          else:
              out.append([e["id"], None])
      return out
check:
  kind: calls
  function: join_pit
  cases:
    - calls:
        - args:
            - [{id: 1, entity_id: "A", time: 10}]
            - [{entity_id: "A", feature_time: 5}, {entity_id: "A", feature_time: 15}]
          save: res
      assertions:
        - {op: eq, left: res, value: [[1, 5]]}
    - calls:
        - args:
            - [{id: 2, entity_id: "B", time: 3}]
            - [{entity_id: "B", feature_time: 5}]
          save: res
      assertions:
        - {op: eq, left: res, value: [[2, null]]}
~~~

~~~ml
kind: task
id: d2-ctrl-pit-review
explanation: "Обычный merge по entity без временного условия подтягивает будущие признаки и при нескольких записях на сущность размножает строки; нужен PIT-join с выбором последнего признака при feature_time <= event_time."
skill: point_in_time_features
type: review
pool: control
prompt: "Проведите ревью функции join_features. Найдите утечку будущих признаков и размножение строк, предложите исправление."
starter: |
  def join_features(events, features):
      return events.merge(features, on="entity_id", how="left")
rubric:
  - id: "leak"
    points: 40
    full: "Указано, что merge без временного ограничения использует будущие признаки; нужно feature_time <= event_time."
    half: "Упомянута утечка, но не сформулировано временное ограничение."
    critical: true
  - id: "multiplication"
    points: 30
    full: "Указано, что many-to-many merge размножает строки события; нужно выбирать последний доступный признак или dedup."
    half: "Упомянуто размножение строк без объяснения причины."
  - id: "fix"
    points: 30
    full: "Предложен корректный PIT-join с latest feature_time <= event_time и сохранением одной строки на событие."
    half: "Предложено частичное исправление без явного latest/dedup."
difficulty: 3
~~~

~~~ml
kind: task
id: d2-ctrl-etl-code
explanation: "UPSERT обновляет существующие записи по ключу id и вставляет новые из batch, поэтому повторное применение того же батча идемпотентно и не создаёт дублей."
skill: etl_elt_pandas
type: code
pool: control
prompt: "Реализуйте upsert_rows(existing, batch): existing и batch — списки dict с ключами id и value. Верните отсортированный список [id, value] после UPSERT по id, где batch перезаписывает existing."
difficulty: 2
starter: |
  def upsert_rows(existing, batch):
      return [[r["id"], r["value"]] for r in existing + batch]
solution: |
  def upsert_rows(existing, batch):
      data = {r["id"]: r["value"] for r in existing}
      for r in batch:
          data[r["id"]] = r["value"]
      return [[k, data[k]] for k in sorted(data)]
check:
  kind: calls
  function: upsert_rows
  cases:
    - calls:
        - args:
            - [{id: 1, value: "a"}]
            - [{id: 1, value: "b"}, {id: 2, value: "c"}]
          save: res
      assertions:
        - {op: eq, left: res, value: [[1, "b"], [2, "c"]]}
    - calls:
        - args:
            - [{id: 2, value: "x"}, {id: 1, value: "y"}]
            - []
          save: res
      assertions:
        - {op: eq, left: res, value: [[1, "y"], [2, "x"]]}
~~~

~~~ml
kind: task
id: d2-ctrl-etl-written
explanation: "Идемпотентность гарантирует одинаковый результат при повторном запуске (UPSERT, partition overwrite), а атомарность — применение всех изменений целиком или полный откат при сбое (BEGIN/COMMIT/ROLLBACK); эти свойства независимы."
skill: etl_elt_pandas
type: written
pool: control
prompt: "Объясните разницу между идемпотентностью и атомарностью загрузки. Приведите пример partition overwrite и транзакции BEGIN/COMMIT/ROLLBACK."
rubric:
  - id: "idempotency"
    points: 35
    full: "Идемпотентность описана как одинаковый результат при повторном запуске; приведён пример UPSERT или partition overwrite."
    half: "Дано общее определение без примера."
  - id: "atomicity"
    points: 35
    full: "Атомарность описана как применение транзакции целиком или откат целиком; упомянуты BEGIN/COMMIT/ROLLBACK."
    half: "Упомянута транзакция без объяснения отката."
  - id: "difference"
    points: 30
    full: "Явно сказано, что свойства независимы: идемпотентная задача может быть не атомарной, и наоборот."
    half: "Различие указано частично."
difficulty: 2
~~~
