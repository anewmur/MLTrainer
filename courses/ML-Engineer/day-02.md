---
id: data-02
order: 2
title: Базовый SQL, ETL/ELT и большие файлы в pandas
skills: [sql_analytics, etl_elt_pandas]
livecoding_default: 5
planned_minutes: 480
---
# Занятие 2. Базовый SQL, ETL/ELT и большие файлы в pandas

Как получить одну строку на клиента, если у одного три заказа, а у другого ни одного? Сначала соберём такую таблицу на SQLite, затем научимся обновлять её повторно и считать по частям.

Нужны основы Python 3.12 (функции, коллекции, циклы, исключения), pandas и базовое чтение таблиц. Контроль открывается отдельно.

## Livecoding

**Два указателя · 30 минут.** Приём «два указателя» (Two Pointers) используют на отсортированных массивах и потоках событий: вместо вложенного перебора всех пар ($O(n^2)$ или $O(n \cdot m)$) по данным идут два индекса (указателя), каждый из которых сдвигается только в одну сторону. За счёт этого каждый индекс делает не более длины списка шагов, за линейное время.

В категории **Two Pointers** реши одну из первых двух задач за 15 минут. Во второй высоты не сортируй. Ещё 15 минут отведи на трассировку задачи 4 или 5. Остальные варианты оставь для повторения.

| № | Задача | Вход | Результат для самопроверки |
|---|---|---|---|
| 1 | Квадраты по порядку. Массив уже отсортирован по возрастанию, но содержит отрицательные числа, поэтому самый большой квадрат лежит либо слева, либо справа. Сравнивай модули на краях и заполняй ответ справа | `[-4,-1,2]` | `[1,4,16]` |
| 2 | Самый вместительный резервуар. Даны высоты вертикальных стенок на расстоянии 1 друг от друга. Выбери две стенки так, чтобы площадь (расстояние между ними, умноженное на меньшую высоту) была максимальной | `[1,8,6,2,5,4,8,3,7]` | `49` |
| 3 | Слей два отсортированных по времени потока событий в один общий список, сохрани повторы | `[1,4,4]` и `[2,4]` | `[1,2,4,4,4]` |
| 4 | Для каждого прогноза найди последний день события строго раньше него (`< t`). Если таких событий ещё не было, верни `None`. Оба списка отсортированы | события `[2,5,8]`, прогнозы `[2,6,8,9]` | `[None,5,5,8]` |
| 5 | Для каждого правого края `t` посчитай, сколько событий попало в полуинтервал `[t−3, t)` — то есть с датой `>= t−3` и `< t`. Оба списка отсортированы | события `[1,2,2,5]`, края `[2,4,5,6]` | `[1,3,2,1]` |

**Разбор пятой задачи.** Проведи две черты (два указателя `l` и `r`) в отсортированном списке событий `[1, 2, 2, 5]`:
- левый указатель `l` стоит перед первым событием с датой не меньше `t−3`;
- правый указатель `r` стоит перед первым событием с датой не меньше `t`.

Расстояние `r − l` между чертами и есть число событий внутри `[t−3, t)`. Проследим по шагам:
- `t = 2`, окно `[−1, 2)`: `l = 0` (перед `1`), `r = 1` (перед первой `2`). Ответ `1 − 0 = 1` (событие `1`).
- `t = 4`, окно `[1, 4)`: `l = 0` (перед `1`), `r = 3` (перед `5`). Ответ `3 − 0 = 3` (события `1, 2, 2`).
- `t = 5`, окно `[2, 5)`: `l = 1` (перед первой `2`), `r = 3` (перед `5`). Ответ `3 − 1 = 2` (обе двойки остаются внутри, пятёрка ещё снаружи).
- `t = 6`, окно `[3, 6)`: `l = 3` (перед `5`), `r = 4` (за концом списка). Ответ `4 − 3 = 1` (событие `5`).

Если правые края `t` идут по возрастанию, оба указателя только двигаются вперёд и каждый проходит список событий не более одного раза.

**Две проверки.** Для событий `[2,2,5]` и окна `[2,5)` сколько элементов войдёт? Почему нельзя продолжить движение только вперёд, если после правой границы 5 пришла граница 2?

Войдут обе двойки. При возврате к 2 правый указатель должен снова оказаться перед ними. Если указатель прошёл все события, его позиция равна длине списка.

[Квадраты](https://leetcode.com/problems/squares-of-a-sorted-array/) · [Резервуар](https://leetcode.com/problems/container-with-most-water/)

## Повторение и контроль

Здесь автоматически появляются задания на повторение и отложенный контроль по навыкам прошлых занятий.

## Основной блок

### Тема 1. Базовый SQL и сборка признаков

На занятие отведено 8 часов. Первый блок — 30 минут на два указателя, 10 минут на повторение и 200 минут на SQL. Второй блок — 40 минут на ETL/ELT, 75 минут на надёжную запись, 100 минут на большие файлы и 25 минут на закрепление. Отложенный контроль в эти 480 минут не входит.

В SQL-редакторе достаточно одного запроса. Для чтения результата используй имена полей и порядок из условия. Если направление сортировки не указано, оно возрастающее. Для задач с файлами блок под `if __name__ == "__main__"` служит для местного запуска рядом с примерами. При написании с нуля размести функцию перед ним. Проверка Python вызывает функцию отдельно и сравнивает возвращённые значения. Требования к способу решения проверяй по коду.

SQL — язык запросов к таблицам. Здесь его выполняет SQLite. Строка описывает один объект или одно событие, столбец — его свойство. Ключ — набор полей, по которому мы различаем записи. В справочнике каждому ключу соответствует одна строка. В журнале один клиент может встретиться много раз.

`NULL` обозначает отсутствие значения. Например, у Льва неизвестен уровень лояльности. Нулевой баланс и пустая строка были бы известными значениями.

В первых двух таблицах приведены все строки основного примера. Для показаний и прогнозов приведены фрагменты. Многоточие в выводе запроса обозначает пропущенные строки. В SQL-редакторе проверка использует также другой набор с той же схемой.

**`clients`** (справочник клиентов; `tier` — уровень лояльности)

| client_id | name | city | tier |
| --- | --- | --- | --- |
| 1 | Ирина | SPb | silver |
| 2 | Лев | Perm | NULL |
| 3 | Григорий | SPb | NULL |
| 4 | Вера | Kazan | gold |
| 5 | Сергей | SPb | silver |
| 6 | Валерия | Kazan | gold |

**`orders`** (журнал заказов; `amount_kopecks` — сумма в копейках, чтобы не терять точность на дробных рублях)

| order_id | client_id | created_at | amount_kopecks | status |
| --- | --- | --- | --- | --- |
| 1 | 1 | 2025-10-01 10:00 | 55000 | paid |
| 2 | 1 | 2025-10-03 14:30 | 100000 | paid |
| 3 | 1 | 2025-10-03 14:30 | 100000 | paid |
| 4 | 2 | 2025-10-01 11:00 | 19999 | new |
| 5 | 2 | 2025-10-02 12:00 | 20000 | canceled |
| 6 | 3 | 2025-10-01 09:00 | 90000 | paid |
| 7 | 3 | 2025-10-02 15:00 | 150050 | paid |
| 8 | 4 | 2025-10-03 10:30 | 30000 | paid |
| 9 | 4 | 2025-10-04 10:30 | 30000 | new |
| 10 | 6 | 2025-09-29 12:35 | 18000 | paid |
| 11 | 6 | 2025-10-03 11:00 | 8500 | canceled |

**`devices`** (устройства и их владельцы)

| device_id | model | owner_id |
| --- | --- | --- |
| 10 | A | 1 |
| 20 | A | 3 |
| 30 | B | 4 |
| 40 | C | 99 |
| 50 | D | NULL |
| 60 | D | NULL |

**`readings`** (поток показаний датчиков; всего 11 строк: у устройства `10` — 5 показаний, у `20` — 3, у `30` — 2, у `40` — 1, у `50` и `60` показаний нет; ниже приведены ключевые строки устройства `10` с пропуском `NULL` и дублем времени)

| reading_id | device_id | measured_at | value |
| --- | --- | --- | --- |
| 1 | 10 | 2025-10-01 12:01 | 18 |
| 2 | 10 | 2025-10-01 12:02 | NULL |
| 3 | 10 | 2025-10-01 12:03 | 26 |
| 4 | 10 | 2025-10-01 12:03 | 28.5 |
| 11 | 10 | 2025-10-01 12:04 | 25 |

**`predictions`** (таблица предсказаний моделей для последующего сравнения ошибок по моделям)

| prediction_id | model | predicted | actual |
| --- | --- | --- | --- |
| 1 | m1 | 0.8 | 1 |
| 2 | m1 | 0.2 | 0 |

У Сергея нет заказов. У Льва они есть, но ни один не оплачен. Заказы 2 и 3 совпадают по времени и сумме, однако их ключи различны. Владелец 99 отсутствует в справочнике, у устройств 50 и 60 владелец неизвестен.

#### 1.1. Как различать имена

Сначала прочитаем столбец справочника. `SELECT name FROM clients` означает «выбери имена из таблицы клиентов». Это исходная форма запроса. Для начала точка уточнит, откуда взято поле.

##### Имя источника

В записи `clients.name` часть слева от точки обозначает таблицу.

```sql
SELECT clients.name FROM clients;
```

| name |
|---|
| Ирина |
| Лев |
| Григорий |
| Вера |
| Сергей |
| Валерия |

Какой заголовок получился? SQLite сохранил имя поля.

##### AS для таблицы

Псевдоним — временное имя. После `AS c` в этом запросе к полям обращаемся через `c`.

```sql
SELECT c.client_id, c.name FROM clients AS c;
```

| client_id | name |
|---|---|
| 1 | Ирина |
| 2 | Лев |
| 3 | Григорий |
| 4 | Вера |
| 5 | Сергей |
| 6 | Валерия |

Что поменялось в самих данных? Ничего.

##### AS для результата

После выражения тот же оператор даёт заголовок выходному столбцу.

```sql
SELECT c.name AS client_name FROM clients AS c;
```

| client_name |
|---|
| Ирина |
| Лев |
| Григорий |
| Вера |
| Сергей |
| Валерия |

Если снова прочитать исходный столбец, его имя останется `name`.

~~~ml
kind: task
id: d2-s0-alias-single
skill: sql_analytics
type: single
difficulty: 1
prompt: У таблицы `clients(client_id, name)` одна строка `(7, "Анна")`. Какой заголовок даст `SELECT c.name AS person FROM clients AS c`?
explanation: Псевдоним столбца — person. Буква c обозначает таблицу.
options:
- id: '0'
  text: name
- id: '1'
  text: person
- id: '2'
  text: c
correct:
- '1'
pool: practice
family: d2-s0-alias-single
revision: 2
~~~

##### ORDER BY

Без сортировки порядок строк не гарантирован. `ORDER BY` упорядочивает результат, по умолчанию по возрастанию (явно — `ASC`). При равенстве первого поля сравнивается второе.

```sql
SELECT c.city, c.client_id FROM clients AS c ORDER BY c.city, c.client_id;
```

| city | client_id |
|---|---|
| Kazan | 4 |
| Kazan | 6 |
| Perm | 2 |
| SPb | 1 |
| SPb | 3 |
| SPb | 5 |

В каком порядке попадут в ответ двое из Казани? Сначала 4, потом 6.

##### DESC

Направление указывают отдельно для каждого поля. `DESC` означает убывание.

```sql
SELECT order_id, amount_kopecks FROM orders ORDER BY amount_kopecks DESC, order_id ASC;
```

| order_id | amount_kopecks |
|---|---|
| 7 | 150050 |
| 2 | 100000 |
| 3 | 100000 |
| 6 | 90000 |
| 1 | 55000 |
| 8 | 30000 |
| 9 | 30000 |
| 5 | 20000 |
| 4 | 19999 |
| 10 | 18000 |
| 11 | 8500 |

Почему 2 раньше 3? Суммы равны, решает номер.

~~~ml
kind: task
id: d2-s0-sort
skill: sql_analytics
type: predict
difficulty: 1
prompt: В `t(id, v)` строки `(3,8), (1,5), (2,8)`. Введи идентификаторы через запятую без пробелов для `SELECT id FROM t ORDER BY v DESC, id ASC`.
explanation: Сначала обе восьмёрки в порядке ключей, затем пятёрка.
expected: 2,3,1
pool: practice
family: d2-s0-sort
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-names-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`clients(client_id, name, city, tier)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. \n\nВыведи идентификатор клиента и имя под заголовком client_name. Порядок — по возрастанию идентификатора.\n\nСтолбцы ответа по порядку — `client_id, client_name`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT c.client_id, c.name AS client_name FROM clients AS c ORDER BY c.name;\n```"
explanation: |-
  Сортировка по имени не гарантирует порядок ключей.

  ```sql
  SELECT c.client_id, c.name AS client_name FROM clients AS c ORDER BY c.client_id;
  ```
project_path: projects/day-02/d2-s0-names-sql/project.yaml
pool: practice
family: d2-s0-names-sql
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-rank-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nВерни сумму каждого заказа под именем price и его номер. Сначала большие суммы, при равенстве — меньший номер.\n\nСтолбцы ответа по порядку — `price, order_id`."
explanation: |-
  Псевдоним результата доступен для сортировки. Направление DESC относится только к цене.

  ```sql
  SELECT o.amount_kopecks AS price, o.order_id FROM orders AS o ORDER BY price DESC, o.order_id;
  ```
project_path: projects/day-02/d2-s0-rank-sql/project.yaml
pool: practice
family: d2-s0-rank-sql
revision: 2
~~~

#### 1.2. Отбор строк и промежуточный результат

Вместо всей таблицы нужны только оплаты. Сначала проверим одно условие на каждой строке.

##### WHERE

Фильтр `WHERE` оставляет строки, для которых условие истинно. Строковый литерал (конкретное текстовое значение) записываем в одинарных кавычках.

```sql
SELECT order_id FROM orders WHERE status = 'paid' ORDER BY order_id;
```

| order_id |
|---|
| 1 |
| 2 |
| 3 |
| 6 |
| 7 |
| 8 |
| 10 |

Остался ли заказ 4? Его статус new.

##### AND

Связка `AND` требует выполнения обоих условий. Сравнения `<`, `>`, `>=` задают числовые границы.

```sql
SELECT order_id FROM orders WHERE status = 'paid' AND amount_kopecks < 50000 ORDER BY order_id;
```

| order_id |
|---|
| 8 |
| 10 |

У заказа 9 подходящая сумма. Почему его нет? Нет оплаты.

~~~ml
kind: task
id: d2-s0-filter-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nВерни номера оплаченных заказов (status равен paid) на сумму от 30000 копеек включительно в порядке возрастания номера.\n\nСтолбцы ответа по порядку — `order_id`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT order_id FROM orders WHERE status = 'paid' AND amount_kopecks > 30000 ORDER BY order_id;\n```"
explanation: |-
  Заказ ровно на пороге проходит.

  ```sql
  SELECT order_id FROM orders WHERE status = 'paid' AND amount_kopecks >= 30000 ORDER BY order_id;
  ```
project_path: projects/day-02/d2-s0-filter-sql/project.yaml
pool: practice
family: d2-s0-filter-sql
revision: 2
~~~

##### VALUES

Когда нужна крошечная таблица для эксперимента, `VALUES` задаёт её строки прямо в запросе.

```sql
VALUES (7, 100), (8, 200);
```

| column1 | column2 |
|---|---|
| 7 | 100 |
| 8 | 200 |

Две пары образуют две строки, в каждой два поля.

##### WITH

Общее табличное выражение (CTE) — имя для результата внутри одного SQL-оператора. `WITH` связывает это имя и запрос. Имена в скобках соответствуют столбцам слева направо.

```sql
WITH tmp(id, price) AS (VALUES (7, 100), (8, 200))
SELECT id FROM tmp WHERE price > 100;
```

| id |
|---|
| 8 |

После точки с запятой имя tmp уже недоступно. Физическое создание таблицы на диске не требуется.

~~~ml
kind: task
id: d2-s0-cte-single
skill: sql_analytics
type: single
difficulty: 1
prompt: В пустой базе SQLite отдельно выполнили `WITH tmp(x) AS (VALUES (7)) SELECT x FROM tmp;`, затем `SELECT x FROM tmp;`. Что произойдёт при втором вызове?
explanation: Имя tmp принадлежало только первому оператору.
options:
- id: '0'
  text: Одна строка с 7
- id: '1'
  text: Ноль строк
- id: '2'
  text: Ошибка поиска таблицы
correct:
- '2'
pool: practice
family: d2-s0-cte-single
revision: 2
~~~

##### Цепочка CTE

Через запятую можно объявить следующее выражение. Оно может читать результат первого.

```sql
WITH paid AS (SELECT order_id, amount_kopecks FROM orders WHERE status = 'paid'),
large AS (SELECT order_id FROM paid WHERE amount_kopecks >= 100000)
SELECT order_id FROM large ORDER BY order_id;
```

| order_id |
|---|
| 2 |
| 3 |
| 7 |

Какие заказы с общей меткой времени сохранились? Оба, 2 и 3.

~~~ml
kind: task
id: d2-s0-cte-predict
skill: sql_analytics
type: predict
difficulty: 1
prompt: |
  Предскажи результат. В `orders` лежат 11 строк: 7 со статусом `'paid'` (суммы `amount_kopecks`: `55000`, `100000`, `100000`, `90000`, `150050`, `30000`, `18000`), 2 — `'new'` (`19999`, `30000`), 2 — `'canceled'` (`20000`, `8500`):

  ```sql
  WITH paid_orders AS (
    SELECT order_id, amount_kopecks
    FROM orders
    WHERE status = 'paid'
  ),
  small_paid AS (
    SELECT order_id
    FROM paid_orders
    WHERE amount_kopecks < 50000
  )
  SELECT order_id
  FROM small_paid;
  ```

  Сколько строк вернёт запрос? Введи одно число.
expected: '2'
explanation: Среди 7 оплаченных заказов (order_id 1, 2, 3, 6, 7, 8, 10) сумму строго меньше 50000 копеек имеют только заказы 8 (30000) и 10 (18000). Итого 2 строки.
pool: practice
family: d2-s0-cte-predict
revision: 2
~~~



~~~ml
kind: task
id: d2-s0-cte-two-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nВ двух последовательных CTE отбери оплаты (paid), затем суммы от 15000 включительно. Выведи client_id и order_id каждой оставшейся строки по возрастанию этих двух ключей.\n\nСтолбцы ответа по порядку — `client_id, order_id`."
explanation: |-
  Второму выражению нужна сумма, поэтому первое должно её вернуть.

  ```sql
  WITH p AS (SELECT client_id, order_id, amount_kopecks FROM orders WHERE status = 'paid'),
  x AS (SELECT client_id, order_id FROM p WHERE amount_kopecks >= 15000)
  SELECT client_id, order_id FROM x ORDER BY client_id, order_id;
  ```
project_path: projects/day-02/d2-s0-cte-two-sql/project.yaml
pool: practice
family: d2-s0-cte-two-sql
revision: 2
~~~

#### 1.3. Соединение по ключу

В журнале есть номер клиента, но нет имени. Для каждого клиента найдём все заказы с тем же номером. Одна строка слева может дать несколько пар.

##### INNER JOIN … ON

Внутреннее соединение строит по одной строке для каждой подходящей пары. После `ON` записывается условие совпадения.

```sql
SELECT c.client_id, o.order_id FROM clients AS c
INNER JOIN orders AS o ON o.client_id = c.client_id ORDER BY c.client_id, o.order_id;
```

| client_id | order_id |
|---|---|
| 1 | 1 |
| 1 | 2 |
| 1 | 3 |
| 2 | 4 |
| 2 | 5 |
| 3 | 6 |
| 3 | 7 |
| 4 | 8 |
| 4 | 9 |
| 6 | 10 |
| 6 | 11 |

Ирина встречается трижды. Где Сергей? С ним не образовалось ни одной пары.

~~~ml
kind: task
id: d2-s0-inner
skill: sql_analytics
type: predict
difficulty: 1
prompt: В `a(id)` ключи 1, 2, 3. В `b(owner)` значения 2, 2, 4. Сколько строк вернёт `SELECT a.id FROM a INNER JOIN b ON a.id=b.owner`? Введи число.
explanation: У второго ключа две пары. У остальных нет совпадений.
expected: '2'
pool: practice
family: d2-s0-inner
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-inner-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`devices(device_id, model, owner_id)` · `clients(client_id, name, city, tier)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. \n\nВерни номер устройства и имя владельца только для устройств с найденным владельцем. Связь — owner_id устройства и client_id клиента. Сортируй по номеру устройства по возрастанию.\n\nСтолбцы ответа по порядку — `device_id, name`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT d.device_id, c.name FROM devices AS d INNER JOIN clients AS c ON c.client_id=d.device_id ORDER BY d.device_id;\n```"
explanation: |-
  Идентификатор устройства обозначает другой объект. С клиентом связан owner_id.

  ```sql
  SELECT d.device_id, c.name FROM devices AS d INNER JOIN clients AS c ON c.client_id=d.owner_id ORDER BY d.device_id;
  ```
project_path: projects/day-02/d2-s0-inner-sql/project.yaml
pool: practice
family: d2-s0-inner-sql
revision: 2
~~~

##### LEFT JOIN

Левое соединение добавляет к найденным парам по одной строке для каждой строки слева без пары. Справа в ней все поля получают NULL.

```sql
SELECT c.client_id, o.order_id FROM clients AS c
LEFT JOIN orders AS o ON o.client_id = c.client_id ORDER BY c.client_id, o.order_id;
```

| client_id | order_id |
|---|---|
| 1 | 1 |
| 1 | 2 |
| 1 | 3 |
| 2 | 4 |
| 2 | 5 |
| 3 | 6 |
| 3 | 7 |
| 4 | 8 |
| 4 | 9 |
| 5 | NULL |
| 6 | 10 |
| 6 | 11 |

Сколько строк добавилось? Одна для Сергея. Три строки Ирины остались тремя.

~~~ml
kind: image
id: d2-s0-fig-1
src: assets/day-02/sql-left-join.svg
alt: Соединение по client_id. 1 · Ирина, три заказа → INNER и LEFT дают 3 строки 5 · Сергей, заказов нет → INNER даёт 0 строк 5 · Сергей, заказов нет → LEFT даёт (5, NULL)
caption: Одна строка без пары появляется лишь у левого соединения.
~~~

~~~ml
kind: task
id: d2-s0-join-predict
skill: sql_analytics
type: predict
difficulty: 1
prompt: |
  Предскажи результат. В таблице `devices` 6 устройств (`10`, `20`, `30`, `40`, `50`, `60`). В таблице `readings` 11 показаний: для устройства `10` — 5 строк, для `20` — 3, для `30` — 2, для `40` — 1, для `50` и `60` показаний нет.

  Сколько строк вернёт запрос? Введи одно число.

  ```sql
  SELECT d.device_id, r.reading_id
  FROM devices AS d
  LEFT JOIN readings AS r ON r.device_id = d.device_id;
  ```
expected: '13'
explanation: Все 11 показаний находят своё устройство (5 + 3 + 2 + 1 = 11), а для устройств 50 и 60 оператор LEFT JOIN сохраняет по одной строке с NULL справа. Итого 11 + 2 = 13.
pool: practice
family: d2-s0-join-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-left-join-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`clients(client_id, name, city, tier)` · `orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nПокажи каждого клиента с именем и всеми его заказами по совпадению client_id. Без заказов оставь одну строку с NULL вместо номера заказа. Сортируй по client_id, затем order_id, оба по возрастанию.\n\nСтолбцы ответа по порядку — `client_id, name, order_id`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT c.client_id, c.name, o.order_id FROM clients AS c INNER JOIN orders AS o ON c.client_id=o.client_id ORDER BY c.client_id, o.order_id;\n```"
explanation: |-
  При внутреннем соединении без пары исчезает весь клиент.

  ```sql
  SELECT c.client_id, c.name, o.order_id FROM clients AS c LEFT JOIN orders AS o ON c.client_id=o.client_id ORDER BY c.client_id, o.order_id;
  ```
project_path: projects/day-02/d2-s0-left-join-sql/project.yaml
pool: practice
family: d2-s0-left-join-sql
revision: 3
~~~



#### 1.4. Как трактовать пропуск

Можно ли отличить неизвестного владельца от указанного, но отсутствующего в справочнике? Для этого проверим значение до и после соединения.

##### IS NULL

Сравнение с NULL через `=` даёт неопределённость. `WHERE` такую строку отбрасывает. Проверка `IS NULL` истинна именно для пропуска.

```sql
SELECT device_id FROM devices WHERE owner_id IS NULL ORDER BY device_id;
```

| device_id |
|---|
| 50 |
| 60 |

Почему нет устройства 40? Номер 99 известен.

##### IS NOT NULL

Обратная проверка отбирает заполненное поле.

```sql
SELECT device_id FROM devices WHERE owner_id IS NOT NULL ORDER BY device_id;
```

| device_id |
|---|
| 10 |
| 20 |
| 30 |
| 40 |

Попадёт ли сюда ноль? Да, это значение.

~~~ml
kind: task
id: d2-s0-missing-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`clients(client_id, name, city, tier)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. \n\nНайди клиентов с отсутствующим tier. Верни их номера по возрастанию. Пустая строка считается известным уровнем.\n\nСтолбцы ответа по порядку — `client_id`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT client_id FROM clients WHERE tier = NULL ORDER BY client_id;\n```"
explanation: |-
  Равенство с NULL не истинно даже для двух пропусков.

  ```sql
  SELECT client_id FROM clients WHERE tier IS NULL ORDER BY client_id;
  ```
project_path: projects/day-02/d2-s0-missing-sql/project.yaml
pool: practice
family: d2-s0-missing-sql
revision: 2
~~~

##### COALESCE

Функция возвращает первый аргумент, отличный от NULL. Подстановка для вывода не изменяет источник.

```sql
SELECT client_id, tier, COALESCE(tier, 'без уровня') AS label FROM clients ORDER BY client_id;
```

| client_id | tier | label |
|---|---|---|
| 1 | silver | silver |
| 2 | NULL | без уровня |
| 3 | NULL | без уровня |
| 4 | gold | gold |
| 5 | silver | silver |
| 6 | gold | gold |

Как поступить с пустой строкой? Она уже заполнена и останется пустой.

~~~ml
kind: task
id: d2-s0-coalesce-predict
skill: sql_analytics
type: predict
difficulty: 1
prompt: |
  Предскажи результат запроса для клиента `2` (Лев), у которого в таблице `clients` в столбце `tier` стоит `NULL`. Что вернёт столбец `tier_clean`?

  ```sql
  SELECT COALESCE(tier, 'unknown') AS tier_clean
  FROM clients
  WHERE client_id = 2;
  ```
expected: unknown
explanation: У клиента 2 (Лев) значение tier равно NULL, поэтому COALESCE переходит к следующему аргументу и возвращает 'unknown'.
pool: practice
family: d2-s0-coalesce-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-coalesce-multi
skill: sql_analytics
type: multi
difficulty: 1
prompt: В `t(id,x)` записаны `(1,NULL), (2,0), (3,7)`. Запрос `SELECT id, COALESCE(x,9) AS y FROM t` формирует пары. Какие пары будут в ответе? Отметь все верные утверждения.
explanation: Первый аргумент пропущен только в строке 1. Вторая сохраняет ноль, третья — 7.
options:
- id: '0'
  text: '`(1,9)`'
- id: '1'
  text: '`(2,9)`'
- id: '2'
  text: '`(2,0)`'
- id: '3'
  text: '`(3,9)`'
correct:
- '0'
- '2'
pool: practice
family: d2-s0-coalesce-multi
revision: 2
~~~



~~~ml
kind: task
id: d2-s0-orphans-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`devices(device_id, model, owner_id)` · `clients(client_id, name, city, tier)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. \n\nНайди устройства, у которых owner_id указан, но такого client_id нет в clients. Верни device_id и owner_id по возрастанию device_id.\n\nСтолбцы ответа по порядку — `device_id, owner_id`."
explanation: |-
  Проверки относятся к разным таблицам. Слева номер задан, справа клиент не найден.

  ```sql
  SELECT d.device_id, d.owner_id FROM devices AS d LEFT JOIN clients AS c ON c.client_id=d.owner_id WHERE d.owner_id IS NOT NULL AND c.client_id IS NULL ORDER BY d.device_id;
  ```
project_path: projects/day-02/d2-s0-orphans-sql/project.yaml
pool: practice
family: d2-s0-orphans-sql
revision: 2
~~~

#### 1.5. Группы и счётчики

Одна строка на заказ удобна для журнала. Для модели нужна одна строка на клиента. Чем заменить несколько заказов в такой строке?

##### GROUP BY

Группировка собирает строки с одинаковым ключом в группу. В результате оставим по одному ключу на группу.

```sql
SELECT client_id FROM orders GROUP BY client_id ORDER BY client_id;
```

| client_id |
|---|
| 1 |
| 2 |
| 3 |
| 4 |
| 6 |

Клиента 5 в журнале нет. Группировка его не создаст. Поле order_id внутри группы неоднозначно, поэтому мы его не выбираем.

##### COUNT(*)

Агрегат сводит группу к одному значению. `COUNT(*)` считает строки, включая строки с пропусками. Без GROUP BY подсчёт идёт по всей выборке.

```sql
SELECT device_id, COUNT(*) AS n FROM readings GROUP BY device_id ORDER BY device_id;
```

| device_id | n |
|---|---|
| 10 | 5 |
| 20 | 3 |
| 30 | 2 |
| 40 | 1 |

Показание 2 внесло единицу, хотя число в нём отсутствует.

~~~ml
kind: task
id: d2-s0-group
skill: sql_analytics
type: predict
difficulty: 1
prompt: В `log(k)` записаны 4, 4, 8, 8, 8. Сколько строк выдаст `SELECT k, COUNT(*) FROM log GROUP BY k`? Введи число.
explanation: Два разных ключа дают две строки с частотами 2 и 3.
expected: '2'
pool: practice
family: d2-s0-group
revision: 1
~~~



##### COUNT(поле)

Этот счётчик пропускает NULL в указанном выражении. После LEFT JOIN сравним размер группы с количеством реальных заказов.

```sql
SELECT c.client_id, COUNT(*) AS n_rows, COUNT(o.order_id) AS n_orders
FROM clients AS c LEFT JOIN orders AS o ON c.client_id=o.client_id
GROUP BY c.client_id ORDER BY c.client_id;
```

| client_id | n_rows | n_orders |
|---|---|---|
| 1 | 3 | 3 |
| 2 | 2 | 2 |
| 3 | 2 | 2 |
| 4 | 2 | 2 |
| 5 | 1 | 0 |
| 6 | 2 | 2 |

Ключ заказа заполнен в каждом реальном заказе. У Сергея единственная строка искусственная.

~~~ml
kind: image
id: d2-s0-fig-2
src: assets/day-02/sql-group-by.svg
alt: Два счётчика одной группы. Клиент 1 · ключи 1, 2, 3 → 3 строки · 3 заказа Клиент 2 · ключи 4, 5 → 2 строки · 2 заказа Клиент 5 · NULL → 1 строка · 0 заказов
caption: COUNT(*) учитывает каждую строку. COUNT(order_id) учитывает каждый непустой номер.
~~~

~~~ml
kind: task
id: d2-s0-count-predict
skill: sql_analytics
type: predict
difficulty: 1
prompt: |
  Предскажи результат. В `devices` 6 устройств, в `readings` 11 показаний (у устройства 40 одна строка с `value` = `NULL`, у 50 и 60 показаний нет). Выполняется:

  ```sql
  SELECT d.device_id, COUNT(*) AS all_rows, COUNT(r.value) AS non_null_vals
  FROM devices AS d
  LEFT JOIN readings AS r ON r.device_id = d.device_id
  GROUP BY d.device_id
  ORDER BY d.device_id;
  ```

  Что вернётся в строке устройства `10` (5 показаний, у одного из них `value = NULL`)? Формат ответа: `all_rows|non_null_vals`.
expected: 5|4
explanation: Для устройства 10 в readings 5 строк (reading_id 1, 2, 3, 4, 11). У reading_id = 2 значение value равно NULL, поэтому COUNT(*) даёт 5, а COUNT(r.value) пропускает NULL и даёт 4.
pool: practice
family: d2-s0-count-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-clicks-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`clients(client_id, name, city, tier)` · `orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nПосчитай заказы всех статусов по совпадению client_id. Выведи один раз каждого клиента из clients и число n_orders (0 без заказов). Порядок — по возрастанию client_id.\n\nСтолбцы ответа по порядку — `client_id, n_orders`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT c.client_id, COUNT(*) AS n_orders FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id GROUP BY c.client_id ORDER BY c.client_id;\n```"
explanation: |-
  В группе клиента без заказов есть одна строка, но нет номера заказа.

  ```sql
  SELECT c.client_id, COUNT(o.order_id) AS n_orders FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id GROUP BY c.client_id ORDER BY c.client_id;
  ```
project_path: projects/day-02/d2-s0-clicks-sql/project.yaml
pool: practice
family: d2-s0-clicks-sql
revision: 3
~~~

~~~ml
kind: task
id: d2-s0-observed-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`devices(device_id, model, owner_id)` · `readings(reading_id, device_id, measured_at, value)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. \n\nДля каждого device_id из devices посчитай количество измерений n_events и число заполненных value под именем n_values. Связь по device_id. При отсутствии измерений нужны два нуля. Сортируй по device_id по возрастанию.\n\nСтолбцы ответа по порядку — `device_id, n_events, n_values`."
explanation: |-
  Измерение с NULL в value имеет номер. Поэтому два счётчика могут различаться.

  ```sql
  SELECT d.device_id, COUNT(r.reading_id) AS n_events, COUNT(r.value) AS n_values FROM devices AS d LEFT JOIN readings AS r ON d.device_id=r.device_id GROUP BY d.device_id ORDER BY d.device_id;
  ```
project_path: projects/day-02/d2-s0-observed-sql/project.yaml
pool: practice
family: d2-s0-observed-sql
revision: 2
~~~

#### 1.6. Суммы и отбор групп

Клиент может набрать 30000 копеек двумя оплатами по 15000. Отбор отдельных покупок по порогу потеряет обе.

##### SUM

Сумма складывает заполненные значения. Если их нет, получается NULL. Равные суммы разных заказов складываются независимо.

```sql
SELECT client_id, SUM(amount_kopecks) AS total FROM orders WHERE status='paid' GROUP BY client_id ORDER BY client_id;
```

| client_id | total |
|---|---|
| 1 | 255000 |
| 3 | 240050 |
| 4 | 30000 |
| 6 | 18000 |

У Ирины получилось 255000. Каждая из двух сотен тысяч входит в итог.



##### HAVING

Условие `HAVING` проверяется для группы. В отличие от WHERE здесь уже известен итог.

```sql
SELECT client_id, SUM(amount_kopecks) AS total FROM orders WHERE status='paid'
GROUP BY client_id HAVING SUM(amount_kopecks) >= 30000 ORDER BY total DESC, client_id;
```

| client_id | total |
|---|---|
| 1 | 255000 |
| 3 | 240050 |
| 4 | 30000 |

У клиента 4 ровно 30000. Граница включена.

~~~ml
kind: task
id: d2-s0-having-single
skill: sql_analytics
type: single
difficulty: 1
prompt: В `orders(client_id,status,amount)` есть две оплаты по 15 одного клиента и один заказ new на 90. Нужны клиенты с суммой оплат от 30. Статус paid уже отобран в WHERE. Какое условие применить для порога?
explanation: Проверяем сумму двух оставшихся строк. Ни одна из этих строк отдельно не достигает 30.
options:
- id: '0'
  text: '`AND amount >= 30` в WHERE'
- id: '1'
  text: '`HAVING SUM(amount) >= 30`'
- id: '2'
  text: '`HAVING COUNT(*) >= 30`'
correct:
- '1'
pool: practice
family: d2-s0-having-single
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-big-buyers-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nСложи суммы заказов paid по client_id. Оставь итоги от 30000 копеек включительно. Сортируй по total по убыванию, затем по client_id по возрастанию.\n\nСтолбцы ответа по порядку — `client_id, total`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT client_id, SUM(amount_kopecks) AS total FROM orders GROUP BY client_id HAVING SUM(amount_kopecks)>=30000 ORDER BY total DESC, client_id;\n```"
explanation: |-
  Без отбора статуса в сумму попадает и неоплаченный заказ.

  ```sql
  SELECT client_id, SUM(amount_kopecks) AS total FROM orders WHERE status='paid' GROUP BY client_id HAVING SUM(amount_kopecks)>=30000 ORDER BY total DESC, client_id;
  ```
project_path: projects/day-02/d2-s0-big-buyers-sql/project.yaml
pool: practice
family: d2-s0-big-buyers-sql
revision: 3
~~~

~~~ml
kind: task
id: d2-s0-frequent-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nПо журналу найди клиентов с двумя и более заказами paid. Выведи client_id и точное число оплат n_paid по возрастанию client_id.\n\nСтолбцы ответа по порядку — `client_id, n_paid`."
explanation: |-
  В отфильтрованном журнале одна строка соответствует одной оплате.

  ```sql
  SELECT client_id, COUNT(*) AS n_paid FROM orders WHERE status='paid' GROUP BY client_id HAVING COUNT(*)>=2 ORDER BY client_id;
  ```
project_path: projects/day-02/d2-s0-frequent-sql/project.yaml
pool: practice
family: d2-s0-frequent-sql
revision: 3
~~~

##### AVG

Среднее арифметическое вычисляется по заполненным числам. Если их нет, `AVG` возвращает NULL.

```sql
SELECT device_id, AVG(value) AS avg_val FROM readings GROUP BY device_id ORDER BY device_id;
```

| device_id | avg_val |
|---|---|
| 10 | 24.375 |
| 20 | 3.6666666666666665 |
| 30 | 0.0 |
| 40 | NULL |

У прибора 40 нет числа, хотя есть запись. У 30 есть настоящий ноль.

##### ROUND

Округляем уже вычисленный итог. Второй аргумент задаёт число десятичных знаков.

```sql
SELECT device_id, ROUND(AVG(value),2) AS avg_val FROM readings GROUP BY device_id HAVING COUNT(value)>0 ORDER BY device_id;
```

| device_id | avg_val |
|---|---|
| 10 | 24.38 |
| 20 | 3.67 |
| 30 | 0.0 |

Устройство 40 теперь исключено условием на количество значений.

~~~ml
kind: task
id: d2-s0-avg
skill: sql_analytics
type: predict
difficulty: 1
prompt: В `r(v)` записаны NULL, 0, 1 и 1. Что вернёт `SELECT ROUND(AVG(v),2) FROM r`? Запиши число с точкой.
explanation: Делим 2 на 3. Ноль входит в знаменатель.
expected: '0.67'
pool: practice
family: d2-s0-avg
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-avg-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`readings(reading_id, device_id, measured_at, value)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. \n\nПо каждому device_id с хотя бы одним заполненным value верни среднее value под именем avg_val с округлением SQLite до двух знаков. Сортируй по device_id по возрастанию.\n\nСтолбцы ответа по порядку — `device_id, avg_val`."
explanation: |-
  Группы без чисел надо исключить отдельно.

  ```sql
  SELECT device_id, ROUND(AVG(value),2) AS avg_val FROM readings GROUP BY device_id HAVING COUNT(value)>0 ORDER BY device_id;
  ```
project_path: projects/day-02/d2-s0-avg-sql/project.yaml
pool: practice
family: d2-s0-avg-sql
revision: 2
~~~

#### 1.7. Оплаты и нули

Снова сравни Льва с Сергеем. Если сначала подобрать все заказы, у Льва уже есть пары. Что станет с ним после проверки статуса?

##### Фильтр после соединения

Условие WHERE отбрасывает и неоплаченные заказы Льва, и строку Сергея с неизвестным статусом.

```sql
SELECT c.client_id, o.order_id FROM clients AS c LEFT JOIN orders AS o ON c.client_id=o.client_id
WHERE o.status='paid' ORDER BY c.client_id,o.order_id;
```

| client_id | order_id |
|---|---|
| 1 | 1 |
| 1 | 2 |
| 1 | 3 |
| 3 | 6 |
| 3 | 7 |
| 4 | 8 |
| 6 | 10 |

В ответе четыре разных клиента. Пятый и второй исчезли по разным причинам.

##### Условие подбора пары

Внутри ON статус ограничивает круг подходящих пар. Если нет подходящего заказа, LEFT JOIN всё равно выводит клиента.

```sql
SELECT c.client_id, o.order_id FROM clients AS c LEFT JOIN orders AS o
ON c.client_id=o.client_id AND o.status='paid' ORDER BY c.client_id,o.order_id;
```

| client_id | order_id |
|---|---|
| 1 | 1 |
| 1 | 2 |
| 1 | 3 |
| 2 | NULL |
| 3 | 6 |
| 3 | 7 |
| 4 | 8 |
| 5 | NULL |
| 6 | 10 |

Теперь у клиентов 2 и 5 одинаковое представление справа.

~~~ml
kind: image
id: d2-s0-fig-3
src: assets/day-02/sql-order.svg
alt: Как читать запрос с группировкой. WITH · имена подзапросов → FROM и JOIN · подбор пар WHERE · отбор строк → GROUP BY и HAVING · группы SELECT · поля результата → ORDER BY · порядок строк
caption: Логическая схема разбора. Движок вправе выбрать другой физический порядок операций.
~~~

~~~ml
kind: task
id: d2-s0-join-multi
skill: sql_analytics
type: multi
difficulty: 1
prompt: |-
  Нужна таблица с одной строкой на каждого клиента из `clients` и числом его оплаченных заказов (`o.status = 'paid'`). Столбцы — `client_id` и `n_paid`. Если оплат нет, должно стоять 0.

  В `clients(client_id)` уникальные ключи 1, 2, 3. В `orders(order_id,client_id,status)` только `(10,1,'paid'), (11,1,'paid'), (12,2,'new')`. Номера заказов заполнены.

  ```sql
  SELECT c.client_id, COUNT(o.order_id) AS n_paid
  FROM clients AS c
  LEFT JOIN orders AS o
    ON o.client_id = c.client_id AND o.status = 'paid'
  GROUP BY c.client_id
  ORDER BY c.client_id;
  ```

  Сравни запрос с вариантом, где проверка статуса переносится из ON в `WHERE o.status = 'paid'` перед GROUP BY. Равенство ключей остаётся в ON. Отметь все верные утверждения.
explanation: У клиента 2 есть только new, у 3 вообще нет заказов. В исходном запросе у каждого из них одна строка с NULL справа. COUNT(order_id) даёт 0, COUNT(*) дал бы 1. После переноса WHERE исключает и new, и NULL.
options:
- id: '0'
  text: Исходный запрос вернёт (1,2), (2,0), (3,0).
- id: '1'
  text: После переноса останется только (1,2).
- id: '2'
  text: После переноса останется также (3,0).
- id: '3'
  text: В исходном запросе COUNT(*) даст те же числа.
correct:
- '0'
- '1'
pool: practice
family: d2-s0-join-multi
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-paid-zero
skill: sql_analytics
type: predict
difficulty: 1
prompt: В `a(id)` ключи 1 и 2. В `b(id,v)` только `(1,0)`. Запрос `SELECT a.id, COALESCE(SUM(b.v),-1) FROM a LEFT JOIN b ON a.id=b.id GROUP BY a.id ORDER BY a.id` вернул две строки. Введи значения второго столбца через запятую без пробелов.
explanation: Для 1 есть нулевое число. Для 2 чисел нет и сработает подстановка.
expected: 0,-1
pool: practice
family: d2-s0-paid-zero
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-paid-filter-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`clients(client_id, name, city, tier)` · `orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nДля каждого клиента из clients верни номера его заказов paid по равенству client_id. Если таких нет, верни одну строку клиента с NULL вместо order_id. Сортируй по client_id и order_id по возрастанию.\n\nСтолбцы ответа по порядку — `client_id, order_id`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT c.client_id, o.order_id FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id WHERE o.status='paid' ORDER BY c.client_id,o.order_id;\n```"
explanation: |-
  Условие в WHERE удаляло клиента без оплат.

  ```sql
  SELECT c.client_id, o.order_id FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id AND o.status='paid' ORDER BY c.client_id,o.order_id;
  ```
project_path: projects/day-02/d2-s0-paid-filter-sql/project.yaml
pool: practice
family: d2-s0-paid-filter-sql
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-paid-sum-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`clients(client_id, name, city, tier)` · `orders(order_id, client_id, created_at, amount_kopecks, status)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nДля каждого клиента из clients посчитай по client_id число заказов paid (n_paid) и их сумму в копейках (paid_total). Если оплат нет, нужны два нуля. Одна строка на клиента по возрастанию client_id.\n\nСтолбцы ответа по порядку — `client_id, n_paid, paid_total`."
explanation: |-
  Счётчик по номеру даёт ноль сам. Для суммы без значений нужна явная замена NULL.

  ```sql
  SELECT c.client_id, COUNT(o.order_id) AS n_paid, COALESCE(SUM(o.amount_kopecks),0) AS paid_total
  FROM clients AS c LEFT JOIN orders AS o ON c.client_id=o.client_id AND o.status='paid'
  GROUP BY c.client_id ORDER BY c.client_id;
  ```
project_path: projects/day-02/d2-s0-paid-sum-sql/project.yaml
pool: practice
family: d2-s0-paid-sum-sql
revision: 3
~~~

#### 1.8. Как соединить два журнала

Признак — величина, которую модель получает на вход. Витрина признаков — таблица для конкретной задачи, например с одной строкой на клиента. Проверим, останется ли число оплат верным после добавления устройств.

##### Клиенты, заказы и устройства

Сначала подберём все заказы клиента. К каждой полученной строке подберём все его устройства. Проверим результат тремя счётчиками.

```sql
SELECT c.client_id, COUNT(*) AS rows_out,
       COUNT(o.order_id) AS n_orders, COUNT(d.device_id) AS n_devices
FROM clients AS c
LEFT JOIN orders AS o ON o.client_id=c.client_id
LEFT JOIN devices AS d ON d.owner_id=c.client_id
GROUP BY c.client_id ORDER BY c.client_id;
```

| client_id | rows_out | n_orders | n_devices |
|---|---|---|---|
| 1 | 3 | 3 | 3 |
| 2 | 2 | 2 | 0 |
| 3 | 2 | 2 | 2 |
| 4 | 2 | 2 | 2 |
| 5 | 1 | 0 | 0 |
| 6 | 2 | 2 | 0 |

У Ирины одно устройство с номером 10. Почему последний счётчик показывает три? Пара (клиент, устройство) повторилась для каждого заказа. У Сергея одна строка, но оба счётчика по ключам равны нулю.

##### Два соединения подряд

Миниатюра для одного клиента. Для каждой уже полученной строки второе соединение снова ищет все подходящие устройства.

```sql
WITH c(id) AS (VALUES (1)), o(id,owner) AS (VALUES (7,1),(8,1)),
d(id,owner) AS (VALUES (10,1),(11,1))
SELECT c.id, o.id AS purchase, d.id AS device
FROM c LEFT JOIN o ON c.id=o.owner LEFT JOIN d ON c.id=d.owner
ORDER BY purchase,device;
```

| id | purchase | device |
|---|---|---|
| 1 | 7 | 10 |
| 1 | 7 | 11 |
| 1 | 8 | 10 |
| 1 | 8 | 11 |

Получились четыре пары. Каждая покупка учтена дважды.

~~~ml
kind: task
id: d2-s0-fanout
skill: sql_analytics
type: predict
difficulty: 1
prompt: В `c(id)` один ключ 4. В `o(owner)` три четвёрки, в `d(owner)` две четвёрки. Сколько строк вернёт `SELECT c.id FROM c LEFT JOIN o ON o.owner=c.id LEFT JOIN d ON d.owner=c.id`?
explanation: Каждая из трёх покупок образует две пары.
expected: '6'
pool: practice
family: d2-s0-fanout
revision: 1
~~~

##### Предварительная агрегация

Сначала получим по строке на ключ в каждом журнале. Теперь присоединение каждого результата даёт не более одного совпадения.

```sql
WITH o AS (SELECT client_id, COUNT(*) AS n FROM orders GROUP BY client_id),
d AS (SELECT owner_id, COUNT(*) AS n FROM devices GROUP BY owner_id)
SELECT c.client_id, COALESCE(o.n,0) AS purchases, COALESCE(d.n,0) AS devices
FROM clients AS c LEFT JOIN o ON c.client_id=o.client_id
LEFT JOIN d ON c.client_id=d.owner_id ORDER BY c.client_id;
```

| client_id | purchases | devices |
|---|---|---|
| 1 | 3 | 1 |
| 2 | 2 | 0 |
| 3 | 2 | 1 |
| 4 | 2 | 1 |
| 5 | 0 | 0 |
| 6 | 2 | 0 |

У Ирины три заказа и одно устройство. Если добавить ей второе устройство, число заказов останется прежним.

~~~ml
kind: task
id: d2-s0-grain
skill: sql_analytics
type: single
difficulty: 1
prompt: У каждого клиента может быть много заказов и устройств. К уникальным clients.client_id слева присоединяют итоги orders по client_id и devices по owner_id. Какое ограничение на оба итога гарантирует ровно одну строку каждого клиента после двух LEFT JOIN по этим ключам?
explanation: При нуле совпадений LEFT JOIN сохранит строку, при одном — дополнит её. Две пары уже увеличат число строк.
options:
- id: '0'
  text: Одинаковое число строк в итогах
- id: '1'
  text: Уникальность ключа в каждом итоге
- id: '2'
  text: Заполненность обоих ключей
correct:
- '1'
pool: practice
family: d2-s0-grain
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-fanfix-sql
skill: sql_analytics
type: project
difficulty: 1
prompt: "В стартовом файле допущена ошибка — найдите и исправьте её.\n\n`clients(client_id, name, city, tier)` · `orders(order_id, client_id, created_at, amount_kopecks, status)` · `devices(device_id, model, owner_id)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nДля каждого клиента верни client_id и число всех заказов n, включая 0. Заказы связаны по client_id, устройства по owner_id. Число устройств не должно влиять на результат. Порядок — по возрастанию client_id.\n\nСтолбцы ответа по порядку — `client_id, n`.\n\nОшибочный запрос из query.sql\n\n```sql\nSELECT c.client_id, COUNT(o.order_id) AS n FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id LEFT JOIN devices AS d ON d.owner_id=c.client_id GROUP BY c.client_id ORDER BY c.client_id;\n```"
explanation: |-
  Устройства в ответе не нужны. Удаление лишнего соединения устраняет повторы.

  ```sql
  SELECT c.client_id, COUNT(o.order_id) AS n FROM clients AS c LEFT JOIN orders AS o ON o.client_id=c.client_id GROUP BY c.client_id ORDER BY c.client_id;
  ```
project_path: projects/day-02/d2-s0-fanfix-sql/project.yaml
pool: practice
family: d2-s0-fanfix-sql
revision: 2
~~~

~~~ml
kind: task
id: d2-s0-two-totals-sql
skill: sql_analytics
type: project
difficulty: 2
prompt: "Напишите с нуля один запрос SQLite.\n\n`clients(client_id, name, city, tier)` · `orders(order_id, client_id, created_at, amount_kopecks, status)` · `devices(device_id, model, owner_id)`. Первый столбец каждой таблицы — уникальный целый ключ без пропусков. Суммы заказов заданы целыми копейками без пропусков. \n\nПо каждому клиенту в порядке client_id верни сумму всех его заказов в копейках total и число устройств devices_count. Используй два CTE. Заказы связаны по client_id, устройства — owner_id с client_id. Для отсутствующих итогов верни нули.\n\nСтолбцы ответа по порядку — `client_id, total, devices_count`."
explanation: |-
  Сумма и число относятся к разным множествам событий. Каждое сворачивается до соединения.

  ```sql
  WITH o AS (SELECT client_id,SUM(amount_kopecks) AS s FROM orders GROUP BY client_id),
  d AS (SELECT owner_id,COUNT(*) AS n FROM devices GROUP BY owner_id)
  SELECT c.client_id,COALESCE(o.s,0) AS total,COALESCE(d.n,0) AS devices_count FROM clients AS c
  LEFT JOIN o ON c.client_id=o.client_id LEFT JOIN d ON c.client_id=d.owner_id ORDER BY c.client_id;
  ```
project_path: projects/day-02/d2-s0-two-totals-sql/project.yaml
pool: practice
family: d2-s0-two-totals-sql
revision: 2
~~~

#### 1.9. SQLite из Python

Как использовать тот же запрос, если на входе списки? Создадим базу в оперативной памяти. Следующие фрагменты выполняются по порядку в одном сеансе.

##### Соединение

Модуль sqlite3 входит в Python. Соединение db даёт доступ к одной базе.

```python
import sqlite3
db = sqlite3.connect(":memory:")
```

| Вход или состояние до шага | После шага |
|---|---|
| Новый вызов connect | Пустая база |

##### CREATE TABLE

Метод execute выполняет один оператор. CREATE TABLE задаёт имя и схему. INTEGER — целые числа, REAL — вещественные, TEXT — текст. В обычной SQLite это предпочтительные типы хранения.

```python
db.execute("CREATE TABLE sample (id INTEGER, v REAL)")
```

| Вход или состояние до шага | После шага |
|---|---|
| Пустая база | sample без строк |

##### INSERT INTO

Запись добавляет строку. Знаки вопроса занимают места параметров. Значения передаются отдельно от текста SQL.

```python
db.execute("INSERT INTO sample VALUES (?, ?)", (1, 5))
```

| Вход или состояние до шага | После шага |
|---|---|
| (1, 5) | 1 строка |

##### executemany

Один и тот же оператор можно повторить для последовательности наборов аргументов. Python None передаётся как SQL NULL.

```python
db.executemany("INSERT INTO sample VALUES (?, ?)", [(2, None), (3, 0)])
```

| Вход или состояние до шага | После шага |
|---|---|
| 2 новых пары | 3 строки всего |

~~~ml
kind: task
id: d2-s0-db-count
skill: sql_analytics
type: predict
difficulty: 1
prompt: Пустую `sample(id,v)` заполнили через sqlite3 парами `[(1,None),(2,0)]`. Что даст `SELECT COUNT(v) FROM sample`? Введи число.
explanation: None стал NULL, а ноль учитывается.
expected: '1'
pool: practice
family: d2-s0-db-count
revision: 1
~~~

##### Чтение строк

Курсор — объект для чтения результата запроса. Метод fetchall возвращает список кортежей. Для проверки преобразуем каждую строку в список.

```python
cur = db.cursor()
rows = cur.execute("SELECT id,v FROM sample ORDER BY id").fetchall()
print([list(row) for row in rows])
```

| Вход или состояние до шага | После шага |
|---|---|
| 3 строки | `[[1,5.0],[2,None],[3,0.0]]` |

##### Завершение работы

close закрывает соединение. Временная база этого соединения исчезает. В функциях закрытие помещают в finally, чтобы оно выполнялось и при ошибке.

```python
db.close()
```

| Вход или состояние до шага | После шага |
|---|---|
| Открытая база в памяти | Соединение закрыто |

~~~ml
kind: task
id: d2-s0-db-life
skill: sql_analytics
type: single
difficulty: 1
prompt: В Python в `a=sqlite3.connect(":memory:")` создали таблицу t с одной строкой. Открыли `b=sqlite3.connect(":memory:")`. Что даст `b.execute("SELECT COUNT(*) FROM t")`?
explanation: Каждое такое соединение открывает независимую базу.
options:
- id: '0'
  text: '0'
- id: '1'
  text: '1'
- id: '2'
  text: Ошибка поиска таблицы
correct:
- '2'
pool: practice
family: d2-s0-db-life
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-db-load
skill: sql_analytics
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `read_ids(rows)` получает список пар [id, v] с уникальными целыми id и числами v. В SQLite загрузи все пары в t и верни список id по возрастанию.

  ```python
  def read_ids(rows):
      import sqlite3
      db = sqlite3.connect(":memory:")
      db.execute("CREATE TABLE t(id INTEGER,v REAL)")
      db.executemany("INSERT INTO t VALUES (?,?)", rows[:1])
      ids = [r[0] for r in db.execute("SELECT id FROM t ORDER BY id")]
      db.close()
      return ids
  ```
explanation: INSERT принимает последовательность пар. Срез до первого элемента терял остальные записи.
solution: |-
  def read_ids(rows):
      import sqlite3
      db = sqlite3.connect(":memory:")
      db.execute("CREATE TABLE t(id INTEGER,v REAL)")
      db.executemany("INSERT INTO t VALUES (?,?)", rows)
      ids = [r[0] for r in db.execute("SELECT id FROM t ORDER BY id")]
      db.close()
      return ids
starter: |-
  def read_ids(rows):
      import sqlite3
      db = sqlite3.connect(":memory:")
      db.execute("CREATE TABLE t(id INTEGER,v REAL)")
      db.executemany("INSERT INTO t VALUES (?,?)", rows[:1])
      ids = [r[0] for r in db.execute("SELECT id FROM t ORDER BY id")]
      db.close()
      return ids
check:
  kind: calls
  function: read_ids
  cases:
  - calls:
    - args:
      - - - 3
          - 1
        - - 1
          - 0
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 1
      - 3
  - calls:
    - args:
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - - - 9
          - 7
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 9
pool: practice
family: d2-s0-db-load
revision: 1
~~~

~~~ml
kind: task
id: d2-s0-cte-mart-sql
family: d2-s0-cte-mart-sql
revision: 1
skill: sql_analytics
type: code
pool: practice
difficulty: 3
prompt: |-
  Напиши с нуля функцию `build_client_mart(clients_rows, orders_rows, devices_rows)`, которая собирает витрину признаков по клиентам с помощью SQL-запроса в `sqlite3` (база в памяти `:memory:`) без размножения строк.

  Вход:
  - `clients_rows` — список пар `[client_id, name]`;
  - `orders_rows` — список четвёрок `[order_id, client_id, amount_kopecks, status]`;
  - `devices_rows` — список пар `[device_id, owner_id]` (`owner_id` может быть `None` или несуществующим).

  Требования:
  1. Создай в `sqlite3` таблицы `clients`, `orders`, `devices` и загрузи в них входные строки.
  2. Собери витрину одним SQL-запросом с `WITH` (два CTE: агрегация оплаченных заказов `status = 'paid'` по `client_id` и агрегация устройств по `owner_id`) и `LEFT JOIN` к `clients`.
  3. Верни список списков `[client_id, n_paid, paid_total, n_devices]`, отсортированный по `client_id` по возрастанию. Для клиентов без оплаченных заказов или устройств подставь `0` через `COALESCE`.

  Идентификаторы объектов уникальны внутри своей таблицы, целые и заполненные. Суммы — целые копейки. Повторяющиеся суммы учитываются все. Списки могут быть пустыми. Связи — orders.client_id = clients.client_id и devices.owner_id = clients.client_id. Закрой соединение после чтения.
starter: |
  # Напишите решение здесь


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s0-cte-mart-sql/
      import json
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      clients_rows = json.loads((data_dir / "clients.json").read_text(encoding="utf-8"))
      orders_rows = json.loads((data_dir / "orders.json").read_text(encoding="utf-8"))
      devices_rows = json.loads((data_dir / "devices.json").read_text(encoding="utf-8"))
      print("clients:", clients_rows)
      print("orders:", orders_rows)
      print("devices:", devices_rows)
      # Раскомментируйте после реализации функции:
      # print(build_client_mart(clients_rows, orders_rows, devices_rows))
solution: |
  def build_client_mart(clients_rows, orders_rows, devices_rows):
      import sqlite3

      conn = sqlite3.connect(":memory:")
      cur = conn.cursor()
      cur.execute("CREATE TABLE clients (client_id INTEGER, name TEXT)")
      cur.execute(
          "CREATE TABLE orders (order_id INTEGER, client_id INTEGER, amount_kopecks INTEGER, status TEXT)"
      )
      cur.execute("CREATE TABLE devices (device_id INTEGER, owner_id INTEGER)")

      cur.executemany("INSERT INTO clients VALUES (?, ?)", clients_rows)
      cur.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", orders_rows)
      cur.executemany("INSERT INTO devices VALUES (?, ?)", devices_rows)

      query = """
      WITH paid_agg AS (
          SELECT client_id,
                 COUNT(order_id) AS n_paid,
                 SUM(amount_kopecks) AS paid_total
          FROM orders
          WHERE status = 'paid'
          GROUP BY client_id
      ),
      dev_agg AS (
          SELECT owner_id AS client_id,
                 COUNT(device_id) AS n_devices
          FROM devices
          WHERE owner_id IS NOT NULL
          GROUP BY owner_id
      )
      SELECT c.client_id,
             COALESCE(p.n_paid, 0) AS n_paid,
             COALESCE(p.paid_total, 0) AS paid_total,
             COALESCE(d.n_devices, 0) AS n_devices
      FROM clients AS c
      LEFT JOIN paid_agg AS p ON p.client_id = c.client_id
      LEFT JOIN dev_agg AS d ON d.client_id = c.client_id
      ORDER BY c.client_id;
      """
      rows = [list(r) for r in cur.execute(query).fetchall()]
      conn.close()
      return rows
check:
  kind: calls
  function: build_client_mart
  cases:
  - calls:
    - args:
      - - - 1
          - Ирина
        - - 2
          - Лев
        - - 3
          - Григорий
        - - 5
          - Сергей
      - - - 1
          - 1
          - 55000
          - paid
        - - 2
          - 1
          - 100000
          - paid
        - - 4
          - 2
          - 19999
          - new
        - - 6
          - 3
          - 90000
          - paid
      - - - 10
          - 1
        - - 11
          - 1
        - - 20
          - 3
        - - 40
          - 99
        - - 50
          - null
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 2
        - 155000
        - 2
      - - 2
        - 0
        - 0
        - 0
      - - 3
        - 1
        - 90000
        - 1
      - - 5
        - 0
        - 0
        - 0
  - calls:
    - args:
      - - - 1
          - Ирина
      - - - 1
          - 1
          - 10000
          - canceled
      - - - 10
          - 1
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 0
        - 0
        - 1
  - calls:
    - args:
      - []
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - - - 5
          - И
        - - 2
          - А
      - - - 2
          - 2
          - 7
          - paid
        - - 4
          - 2
          - 7
          - paid
        - - 8
          - 2
          - 1
          - new
      - - - 2
          - 5
        - - 1
          - 2
        - - 8
          - 2
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 2
        - 2
        - 14
        - 2
      - - 5
        - 0
        - 0
        - 1
explanation: |
  Предварительная агрегация в двух CTE (`paid_agg` и `dev_agg`) гарантирует не более одной строки на `client_id` в каждой правой таблице. После этого два `LEFT JOIN` к `clients` не размножают строки, а `COALESCE(..., 0)` заменяет `NULL` нулями.
hints:
- Проверь клиента с двумя заказами и двумя устройствами.
~~~

#### Источники и прототипы задач

[SQLite — SELECT](https://www.sqlite.org/lang_select.html) · [CTE](https://www.sqlite.org/lang_with.html) · [Агрегаты](https://www.sqlite.org/lang_aggfunc.html) · [Python 3.12 — sqlite3](https://docs.python.org/3.12/library/sqlite3.html)

Прототипы для соединения и подсчёта — [Combine Two Tables](https://leetcode.com/problems/combine-two-tables/) и [Customer Who Visited but Did Not Make Any Transactions](https://leetcode.com/problems/customer-who-visited-but-did-not-make-any-transactions/). Условия и наборы для магазина адаптированы под курс.

### Тема 2. ETL, ELT и большие файлы в pandas

Таблица из первой темы нужна каждое утро. Теперь важны три решения. Где считать признаки? Что произойдёт при повторе загрузки? Что нужно держать в памяти?

#### 2.1. Где преобразовывать данные

Конвейер — последовательность шагов обработки. Извлечение (Extract) забирает данные из источника, преобразование (Transform) меняет их состав или форму, загрузка (Load) записывает в целевое хранилище.

##### CSV и StringIO

CSV хранит таблицу текстом, в наших файлах поля разделены запятыми. StringIO позволяет читать строку как открытый текстовый файл. Таблица pandas называется DataFrame.

```python
import io
import pandas as pd
text = "id,v\n1,2\n1,3\n2,0\n"
df = pd.read_csv(io.StringIO(text))
```

| Вход или состояние до шага | После шага |
|---|---|
| Заголовок и 3 записи | Столбцы id и v, три строки |

##### Отбор в pandas

Сравнение столбца с числом даёт по одному логическому значению на строку. Внешние скобки оставляют строки с истинным значением.

```python
positive = df[df["v"] > 0]
```

| Вход или состояние до шага | После шага |
|---|---|
| 2, 3, 0 | 2, 3 |

##### ETL

При ETL пересчитываем до загрузки. groupby собирает группы как GROUP BY в 1.5. Параметр as_index=False сохраняет ключ обычным столбцом.

```python
ready = positive.groupby("id", as_index=False)["v"].sum()
```

| Вход или состояние до шага | После шага |
|---|---|
| (1,2), (1,3) | Для загрузки готова (1,5) |

##### Передача строк

itertuples выдаёт строки как кортежи с именованными полями. Для колонок id и v доступны r.id и r.v.

```python
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE totals(id INTEGER, v INTEGER)")
db.executemany("INSERT INTO totals VALUES (?,?)", [(int(r.id),int(r.v)) for r in ready.itertuples()])
```

| Вход или состояние до шага | После шага |
|---|---|
| Готовый итог | В totals одна запись |

##### ELT

При ELT сначала загрузим исходные записи в хранилище. Преобразование выполняется уже там. При передаче пропусков из pandas проверка pd.isna распознаёт отсутствующее число.

```python
db.execute("CREATE TABLE raw(id INTEGER,v REAL)")
db.executemany("INSERT INTO raw VALUES (?,?)", [(int(r.id), None if pd.isna(r.v) else float(r.v)) for r in df.itertuples()])
```

| Вход или состояние до шага | После шага |
|---|---|
| Исходный df | В raw три записи |

##### Создание таблицы из запроса

CREATE TABLE … AS SELECT сохраняет результат выборки. В примере база новая, имя ещё свободно.

```python
db.execute("CREATE TABLE stats AS SELECT id, SUM(v) AS s FROM raw GROUP BY id")
```

| Вход или состояние до шага | После шага |
|---|---|
| Три записи | Два итога по ключам 1 и 2 |

~~~ml
kind: task
id: d2-s1-etl-single
skill: etl_elt_pandas
type: single
difficulty: 1
prompt: Скрипт копирует все сырые заказы в аналитическую базу. Затем в ней выполняется SQL для расчёта дневных сумм. Какой порядок шагов описывает этот процесс?
explanation: Дневные суммы вычисляются после попадания исходных строк в хранилище. Это ELT.
options:
- id: '0'
  text: ETL
- id: '1'
  text: ELT
- id: '2'
  text: Только извлечение и загрузка
correct:
- '1'
pool: practice
family: d2-s1-etl-single
revision: 3
~~~

~~~ml
kind: task
id: d2-s1-elt-tradeoff-multi
skill: etl_elt_pandas
type: multi
difficulty: 1
prompt: Для одной базы запрещено хранить телефоны даже временно. Другой базе разрешено хранить исходные показания год и ежемесячно пересчитывать по ним признаки. Какие решения удовлетворяют этим условиям? Отметь все верные утверждения.
explanation: Первой базе нельзя даже временно принять исходный телефон. Во второй сохраняются все наблюдения, поэтому расчёт можно менять без повторного извлечения.
options:
- id: '0'
  text: ETL с удалением телефонов до загрузки
- id: '1'
  text: ELT с удалением телефонов после записи
- id: '2'
  text: ELT с хранением исходных показаний
- id: '3'
  text: Хранение только средних для пересчёта любых признаков
correct:
- '0'
- '2'
pool: practice
family: d2-s1-elt-tradeoff-multi
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-etl-fix
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `paid_only(rows)` получает список пар [id, status]. Реализуй шаг ETL до записи в базу. Верни список номеров со статусом paid в исходном порядке. В хранилище не должны попадать остальные статусы.

  ```python
  def paid_only(rows):
      return [i for i,s in rows if s != "new"]
  ```
explanation: Исключение только new пропускает canceled.
solution: |-
  def paid_only(rows):
      return [i for i,s in rows if s == "paid"]
starter: |-
  def paid_only(rows):
      return [i for i,s in rows if s != "new"]
check:
  kind: calls
  function: paid_only
  cases:
  - calls:
    - args:
      - - - 1
          - paid
        - - 2
          - canceled
        - - 3
          - new
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 1
  - calls:
    - args:
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - - - 5
          - paid
        - - 1
          - paid
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 5
      - 1
pool: practice
family: d2-s1-etl-fix
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-etl-elt-code
family: d2-s1-etl-elt-code
revision: 2
skill: etl_elt_pandas
type: code
pool: practice
difficulty: 2
prompt: |-
  Напиши с нуля функцию `run_etl_and_elt(orders_csv, readings_csv)`, которая в одной базе `sqlite3` (`:memory:`) реализует **оба** конвейера на двух разных наборах данных. Каждый вызов создаёт новую базу. Загрузи каждый набор один раз, без дописывания (`append`) к прежним данным.

  Вход:
  - `orders_csv` — строка CSV со столбцами `order_id,client_id,amount_kopecks,status`;
  - `readings_csv` — строка CSV со столбцами `reading_id,device_id,value` (в `value` возможны пустые значения).

  Требования:
  1. **ETL для `orders_csv`:** прочитай CSV через `pandas`, в Python оставь только `status == "paid"`, посчитай сумму `amount_kopecks` по `client_id` и загрузи готовую витрину в таблицу `etl_paid_totals(client_id INTEGER, paid_total INTEGER)` в SQLite.
  2. **ELT для `readings_csv`:** сначала загрузи все сырые строки в таблицу `raw_readings(reading_id INTEGER, device_id INTEGER, value REAL)` в SQLite (пустые значения — как `NULL`), а затем SQL-запросом внутри SQLite создай витрину `elt_device_avg(device_id, avg_val)` со средним `ROUND(AVG(value), 2)` по `device_id` (устройства, у которых все `value` равны `NULL`, исключи через `HAVING COUNT(value) > 0`).
  3. Верни словарь:
     - `"etl"`: отсортированный по `client_id` список `[client_id, paid_total]`, прочитанный из `etl_paid_totals`;
     - `"elt"`: отсортированный по `device_id` список `[device_id, avg_val]`, прочитанный из `elt_device_avg`.

  Оба текста имеют заголовок, после него может не быть записей. Все идентификаторы и копейки — целые числа. В ETL включай только клиентов с оплатами. Обе сортировки по возрастанию. Закрой соединение.
starter: |
  # Напишите решение здесь


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s1-etl-elt-code/
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      orders_csv = (data_dir / "orders.csv").read_text(encoding="utf-8")
      readings_csv = (data_dir / "readings.csv").read_text(encoding="utf-8")
      print("orders_csv:\n" + orders_csv)
      print("readings_csv:\n" + readings_csv)
      # Раскомментируйте после реализации функции:
      # print(run_etl_and_elt(orders_csv, readings_csv))
solution: |
  def run_etl_and_elt(orders_csv, readings_csv):
      import io
      import sqlite3
      import pandas as pd

      conn = sqlite3.connect(":memory:")
      cur = conn.cursor()

      # 1. ETL: Transform в pandas, затем Load готовой витрины
      df_orders = pd.read_csv(io.StringIO(orders_csv))
      paid = df_orders[df_orders["status"] == "paid"]
      totals = paid.groupby("client_id", as_index=False)["amount_kopecks"].sum()

      cur.execute(
          "CREATE TABLE etl_paid_totals (client_id INTEGER, paid_total INTEGER)"
      )
      cur.executemany(
          "INSERT INTO etl_paid_totals (client_id, paid_total) VALUES (?, ?)",
          [(int(r.client_id), int(r.amount_kopecks)) for r in totals.itertuples()],
      )

      # 2. ELT: Load сырых данных, затем Transform через SQL в SQLite
      df_readings = pd.read_csv(io.StringIO(readings_csv))
      cur.execute(
          "CREATE TABLE raw_readings (reading_id INTEGER, device_id INTEGER, value REAL)"
      )
      raw_rows = [
          (
              int(r.reading_id),
              int(r.device_id),
              None if pd.isna(r.value) else float(r.value),
          )
          for r in df_readings.itertuples()
      ]
      cur.executemany(
          "INSERT INTO raw_readings (reading_id, device_id, value) VALUES (?, ?, ?)",
          raw_rows,
      )

      cur.execute(
          """
          CREATE TABLE elt_device_avg AS
          SELECT device_id,
                 ROUND(AVG(value), 2) AS avg_val
          FROM raw_readings
          GROUP BY device_id
          HAVING COUNT(value) > 0
          """
      )

      etl_out = [
          [int(r[0]), int(r[1])]
          for r in cur.execute(
              "SELECT client_id, paid_total FROM etl_paid_totals ORDER BY client_id"
          ).fetchall()
      ]
      elt_out = [
          [int(r[0]), float(r[1])]
          for r in cur.execute(
              "SELECT device_id, avg_val FROM elt_device_avg ORDER BY device_id"
          ).fetchall()
      ]
      conn.close()
      return {"etl": etl_out, "elt": elt_out}
check:
  kind: calls
  function: run_etl_and_elt
  cases:
  - calls:
    - args:
      - |
        order_id,client_id,amount_kopecks,status
        1,1,55000,paid
        2,1,100000,paid
        3,2,19999,new
        4,3,90000,paid
      - |
        reading_id,device_id,value
        1,10,18
        2,10,
        3,10,27
        4,20,
        5,30,10.5
      save: res
    assertions:
    - op: eq
      left: res
      value:
        etl:
        - - 1
          - 155000
        - - 3
          - 90000
        elt:
        - - 10
          - 22.5
        - - 30
          - 10.5
  - calls:
    - args:
      - |
        order_id,client_id,amount_kopecks,status
        1,4,30000,canceled
      - |
        reading_id,device_id,value
        1,10,20
        2,10,21
      save: res
    assertions:
    - op: eq
      left: res
      value:
        etl: []
        elt:
        - - 10
          - 20.5
  - calls:
    - args:
      - |
        order_id,client_id,amount_kopecks,status
      - |
        reading_id,device_id,value
      save: result
    assertions:
    - op: eq
      left: result
      value:
        etl: []
        elt: []
  - calls:
    - args:
      - |
        order_id,client_id,amount_kopecks,status
        2,7,3,paid
        3,7,8,new
        1,1,0,paid
      - |
        reading_id,device_id,value
        1,9,0
        2,7,1
        3,7,2
        4,7,1
      save: result
    assertions:
    - op: eq
      left: result
      value:
        etl:
        - - 1
          - 0
        - - 7
          - 3
        elt:
        - - 7
          - 1.33
        - - 9
          - 0.0
explanation: В ETL до границы базы доходят лишь суммы. В ELT в raw_readings попадают и пропуски. AVG игнорирует их, HAVING исключает группы без чисел. Новая база при каждом вызове сама по себе не проверяет повторную запись в существующие таблицы.
hints:
- Где должны оказаться сырые измерения?
- Проверь группу, состоящую из пропусков.
~~~

#### 2.2. Надёжная идемпотентная запись

У записи три проверки. Что изменится при повторе пакета? Что делать, если из новой выгрузки исчезла строка? Что останется в таблице при сбое между удалением и вставкой?

#### 2.2.1. Повторная загрузка и UPSERT

Идемпотентность означает, что повторное применение одного и того же пакета к уже обновлённой таблице оставляет её состояние прежним. Для операции F с фиксированным пакетом это F(F(S)) = F(S).

##### Добавление строк

В режиме append каждая запись добавляется заново. Для журнала разных событий это естественно. При повторной доставке одного пакета возникает дубль.

```python
rows = [(7,10)]
rows.append((7,10))
```

| Вход или состояние до шага | После шага |
|---|---|
| Одна копия | Две копии |

~~~ml
kind: task
id: d2-s1-append-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: |
  В витрине за дату `2025-10-03` лежат 3 строки. Ночное задание работает в режиме `append`: оно просто дописывает строки в конец таблицы.

  Задание запустили повторно с теми же входными данными — теми же 3 строками за `2025-10-03`.

  Сколько строк за дату `2025-10-03` окажется в витрине? Введи одно число.
expected: '6'
explanation: |
  Append не удаляет старые строки и не проверяет ключи. Старые 3 строки остаются, и к ним добавляются ещё 3 такие же.
pool: practice
family: d2-s1-append-predict
revision: 2
~~~

##### PRIMARY KEY

Первичный ключ запрещает повтор номера. При повторной вставке существующего номера обычный INSERT вызовет sqlite3.IntegrityError — нарушение ограничения таблицы.

```python
db.execute("CREATE TABLE prices(id INTEGER PRIMARY KEY, price INTEGER)")
db.execute("INSERT INTO prices VALUES (?,?)",(7,10))
```

| Вход или состояние до шага | После шага |
|---|---|
| Пустая таблица | Один товар 7 по цене 10 |

##### ON CONFLICT

UPSERT вставляет новую строку или обновляет имеющуюся по ключу. excluded.price — цена из поступившей строки. Здесь записываем абсолютную цену. Прибавление этой цены на каждом повторе давало бы другой итог.

```python
stmt = """INSERT INTO prices VALUES (?,?)
          ON CONFLICT(id) DO UPDATE SET price=excluded.price"""
db.executemany(stmt, [(7,12),(8,3),(7,12)])
```

| Вход или состояние до шага | После шага |
|---|---|
| (7,10) | (7,12), (8,3) |

~~~ml
kind: task
id: d2-s1-upsert-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: |
  В целевой таблице 2 строки: `order_id = 1` с суммой `55000` и `order_id = 2` с суммой `100000`.

  Пришёл пакет из 3 строк:
  - `order_id = 2` с суммой `120000`
  - `order_id = 3` с суммой `90000`
  - `order_id = 4` с суммой `19999`

  Выполняется UPSERT по ключу `order_id` с заменой суммы входящей суммой.

  Сколько строк станет в таблице и какая сумма будет у строки с `order_id = 2`? Формат ответа: `число_строк|сумма`.
expected: 4|120000
explanation: |
  Ключ `2` уже был в таблице, поэтому его сумма обновляется до `120000`. Ключи `3` и `4` новые, они вставляются.
pool: practice
family: d2-s1-upsert-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-s1-sql-upsert-code
family: d2-s1-sql-upsert-code
revision: 1
skill: etl_elt_pandas
type: code
pool: practice
difficulty: 1
prompt: |-
  Функция `upsert_orders_sql(initial_rows, batch_rows)` создаёт в памяти SQLite таблицу `wh_orders(order_id INTEGER PRIMARY KEY, amount_kopecks INTEGER)`, загружает `initial_rows`, затем применяет `batch_rows` **дважды подряд** (имитация повторного запуска) и возвращает отсортированный по `order_id` список `[order_id, amount_kopecks]`.

  В стартовом файле допущена ошибка — найдите и исправьте её. Используйте UPSERT в SQLite.

  Оба аргумента — списки пар целых чисел [order_id, amount_kopecks]. Начальные ключи уникальны. При повторении номера в пакете побеждает последняя сумма. В результате один вложенный список на ключ, по возрастанию ключа.

  ```python
  def upsert_orders_sql(initial_rows, batch_rows):
      import sqlite3

      conn = sqlite3.connect(":memory:")
      cur = conn.cursor()
      cur.execute(
          "CREATE TABLE wh_orders (order_id INTEGER PRIMARY KEY, amount_kopecks INTEGER)"
      )
      cur.executemany(
          "INSERT INTO wh_orders (order_id, amount_kopecks) VALUES (?, ?)",
          initial_rows,
      )
      for _ in range(2):
          cur.executemany(
              "INSERT INTO wh_orders (order_id, amount_kopecks) VALUES (?, ?)",
              batch_rows,
          )
      rows = [
          [int(r[0]), int(r[1])]
          for r in cur.execute(
              "SELECT order_id, amount_kopecks FROM wh_orders ORDER BY order_id"
          ).fetchall()
      ]
      conn.close()
      return rows
  ```
starter: |
  def upsert_orders_sql(initial_rows, batch_rows):
      import sqlite3

      conn = sqlite3.connect(":memory:")
      cur = conn.cursor()
      cur.execute(
          "CREATE TABLE wh_orders (order_id INTEGER PRIMARY KEY, amount_kopecks INTEGER)"
      )
      cur.executemany(
          "INSERT INTO wh_orders (order_id, amount_kopecks) VALUES (?, ?)",
          initial_rows,
      )
      for _ in range(2):
          cur.executemany(
              "INSERT INTO wh_orders (order_id, amount_kopecks) VALUES (?, ?)",
              batch_rows,
          )
      rows = [
          [int(r[0]), int(r[1])]
          for r in cur.execute(
              "SELECT order_id, amount_kopecks FROM wh_orders ORDER BY order_id"
          ).fetchall()
      ]
      conn.close()
      return rows


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s1-sql-upsert-code/
      import json
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      initial_rows = json.loads((data_dir / "initial.json").read_text(encoding="utf-8"))
      batch_rows = json.loads((data_dir / "batch.json").read_text(encoding="utf-8"))
      print(upsert_orders_sql(initial_rows, batch_rows))
solution: |
  def upsert_orders_sql(initial_rows, batch_rows):
      import sqlite3

      conn = sqlite3.connect(":memory:")
      cur = conn.cursor()
      cur.execute(
          "CREATE TABLE wh_orders (order_id INTEGER PRIMARY KEY, amount_kopecks INTEGER)"
      )
      cur.executemany(
          "INSERT INTO wh_orders (order_id, amount_kopecks) VALUES (?, ?)",
          initial_rows,
      )
      upsert_sql = """
          INSERT INTO wh_orders (order_id, amount_kopecks)
          VALUES (?, ?)
          ON CONFLICT(order_id) DO UPDATE
          SET amount_kopecks = excluded.amount_kopecks
      """
      for _ in range(2):
          cur.executemany(upsert_sql, batch_rows)
      rows = [
          [int(r[0]), int(r[1])]
          for r in cur.execute(
              "SELECT order_id, amount_kopecks FROM wh_orders ORDER BY order_id"
          ).fetchall()
      ]
      conn.close()
      return rows
check:
  kind: calls
  function: upsert_orders_sql
  cases:
  - calls:
    - args:
      - - - 2
          - 100000
        - - 3
          - 100000
      - - - 3
          - 99000
        - - 8
          - 30000
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 2
        - 100000
      - - 3
        - 99000
      - - 8
        - 30000
  - calls:
    - args:
      - - - 1
          - 55000
      - - - 1
          - 60000
        - - 1
          - 65000
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 65000
  - calls:
    - args:
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - - - 7
          - 1
        - - 1
          - 2
      - - - 5
          - 0
        - - 1
          - 0
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 1
        - 0
      - - 5
        - 0
      - - 7
        - 1
explanation: |
  Обычный `INSERT INTO` падает с `IntegrityError`, когда ключ `order_id` уже существует в таблице с `PRIMARY KEY`. Конструкция `ON CONFLICT(order_id) DO UPDATE SET amount_kopecks = excluded.amount_kopecks` обновляет существующую строку и делает повторный запуск идемпотентным.
hints:
- Как отличить входящую сумму от сохранённой?
~~~

~~~ml
kind: task
id: d2-s1-retry
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напиши с нуля `apply_twice(initial, batch)`. Оба входа — списки пар целых чисел [id, цена]. Начальные ключи уникальны. В Python дважды примени пакет к текущему состоянию. Последняя цена каждого id заменяет прежнюю. Верни [снимок после первого прохода, снимок после второго]. Каждый снимок — список пар [id, цена] по возрастанию id.
explanation: Снимок строится заново на каждом проходе. Запись абсолютного значения позволяет безопасно повторить пакет.
solution: |-
  def apply_twice(initial, batch):
      state = dict(initial)
      result = []
      for _ in range(2):
          for k,v in batch:
              state[k] = v
          result.append([[k,state[k]] for k in sorted(state)])
      return result
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: apply_twice
  cases:
  - calls:
    - args:
      - - - 3
          - 1
      - - - 2
          - 7
        - - 2
          - 9
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - - 2
          - 9
        - - 3
          - 1
      - - - 2
          - 9
        - - 3
          - 1
  - calls:
    - args:
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - []
      - []
  - calls:
    - args:
      - - - 1
          - 9
      - - - 1
          - 0
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - - 1
          - 0
      - - - 1
          - 0
pool: practice
family: d2-s1-retry
revision: 2
~~~

#### 2.2.2. Замена данных за дату

Партиция — часть набора, здесь все строки одного дня. Если пришла полная новая версия дня, одного UPSERT мало. При удалении записи в источнике в новом пакете для неё вообще не будет ключа.

##### DELETE

Удаление по условию затрагивает только выбранные строки. Для примера возьмём уже известную таблицу prices. Вместо номера товара у дневной таблицы в условии будет дата.

```python
db.execute("DELETE FROM prices WHERE id = ?", (7,))
```

| Вход или состояние до шага | После шага |
|---|---|
| (7,12), (8,3) | Остаётся (8,3) |

~~~ml
kind: task
id: d2-s1-partition-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: |
  Партиция за дату `2025-10-01` сейчас содержит 5 строк. Задание работает так: удаляет старые строки за `2025-10-01` и записывает новые строки за ту же дату.

  Задание запустили повторно с теми же входными данными — снова с теми же 5 строками за `2025-10-01`.

  Сколько строк окажется в партиции после повторного запуска? Введи одно число.
expected: '5'
explanation: |
  Перезапись сначала убирает старый срез за дату, потом записывает новый. После повторного запуска остаются те же 5 строк, без дублей.
pool: practice
family: d2-s1-partition-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-s1-stale
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: В таблице за 3 мая ключи 1, 2, 3. Полный новый снимок за 3 мая содержит только 2 и 4. Выполнили UPSERT по дате и ключу без удаления. Сколько старых ключей, которых нет в снимке, останется за 3 мая?
explanation: 1 и 3 не попали в пакет и сохранились.
expected: '2'
pool: practice
family: d2-s1-stale
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-partition-fix
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `replace_day(rows, day, fresh)` получает список пар [дата, id], строку даты и новый список пар только за эту дату. Верни все остальные даты и полную новую версию дня, сохранив порядок старых строк, затем новых.

  ```python
  def replace_day(rows, day, fresh):
      return rows + fresh
  ```
explanation: Даже пустой снимок полностью заменяет прежнюю дату.
solution: |-
  def replace_day(rows, day, fresh):
      return [r for r in rows if r[0] != day] + fresh
starter: |-
  def replace_day(rows, day, fresh):
      return rows + fresh
check:
  kind: calls
  function: replace_day
  cases:
  - calls:
    - args:
      - - - a
          - 1
        - - b
          - 2
      - a
      - - - a
          - 3
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - b
        - 2
      - - a
        - 3
  - calls:
    - args:
      - - - a
          - 1
      - a
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - []
      - b
      - - - b
          - 2
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - b
        - 2
pool: practice
family: d2-s1-partition-fix
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-partition-range
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напиши с нуля `refresh(rows, days, batch)`. rows и batch — списки пар [дата YYYY-MM-DD, целый id]. Замени все строки дат из списка days содержимым batch. В нём могут отсутствовать отдельные даты из days, посторонних дат нет. Верни все пары по возрастанию даты и id.
explanation: Даты замены задаются явно. Если вывести их только из пакета, пустые дни останутся старыми.
solution: |-
  def refresh(rows, days, batch):
      chosen = set(days)
      return sorted([r for r in rows if r[0] not in chosen] + batch)
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: refresh
  cases:
  - calls:
    - args:
      - - - '2025-01-02'
          - 8
        - - '2025-01-01'
          - 7
      - - '2025-01-02'
        - '2025-01-03'
      - - - '2025-01-03'
          - 1
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - '2025-01-01'
        - 7
      - - '2025-01-03'
        - 1
  - calls:
    - args:
      - []
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - - - '2025-01-03'
          - 2
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - '2025-01-03'
        - 2
pool: practice
family: d2-s1-partition-range
revision: 2
~~~

#### 2.2.3. Атомарность и транзакции `BEGIN`/`ROLLBACK`/`COMMIT`

Атомарность означает, что изменения применяются целиком или не применяются вовсе. Транзакция объединяет операции в такую единицу. Сравним с повтором из раздела 2.2.1. Там мы изучали два успешных запуска. Здесь один не дошёл до конца.

##### Фиксация

commit закрепляет уже выполненные изменения. В sqlite3 Python 3.12 при настройках по умолчанию операции записи могут сами открыть транзакцию. Перед явным началом новой завершим предыдущую.

```python
db.commit()
```

| Вход или состояние до шага | После шага |
|---|---|
| Осталась цена (8,3) | Базовое состояние сохранено |

##### BEGIN

Явно начинаем транзакцию.

```python
db.execute("BEGIN")
db.execute("DELETE FROM prices WHERE id=8")
```

| Вход или состояние до шага | После шага |
|---|---|
| (8,3) | Внутри соединения строк нет |

##### NOT NULL

Ограничение запрещает пропуск. Если вставить None в поле с таким ограничением, SQLite отвергнет запись.

```python
db.execute("CREATE TABLE checked(v INTEGER NOT NULL)")
```

| Вход или состояние до шага | После шага |
|---|---|
| Открытая транзакция | В checked допускаются только заполненные v |

##### ROLLBACK

Откат отменяет все изменения текущей транзакции. Ошибка одной вставки не гарантирует отмены предшествующего удаления, поэтому откат запрашиваем явно.

```python
try:
    db.execute("INSERT INTO checked VALUES (?)", (None,))
except sqlite3.IntegrityError:
    db.rollback()
```

| Вход или состояние до шага | После шага |
|---|---|
| Ошибка после удаления | Вернулась цена (8,3), создание checked отменено |

##### COMMIT

В успешной ветке подтверждаем операции вместе. SQL-команды COMMIT и ROLLBACK соответствуют завершению явно открытой транзакции.

```python
db.execute("BEGIN")
db.execute(stmt,(8,6))
db.commit()
db.close()
```

| Вход или состояние до шага | После шага |
|---|---|
| (8,3) | Зафиксирована (8,6) |

~~~ml
kind: image
id: d2-fig-5
src: assets/day-02/idempotency.svg
alt: Два независимых испытания. Повтор · append без ключа → Копии накапливаются Повтор · замена дня → Содержимое дня то же Сбой · откат транзакции → Сохранён старый день
caption: Успешный повтор и аварийный обрыв проверяют разные свойства.
~~~

~~~ml
kind: task
id: d2-s1-idem-atomic-multi
skill: etl_elt_pandas
type: multi
difficulty: 1
prompt: Задание A добавляет пакет из двух строк в одной транзакции без уникального ключа. Задание B удаляет день, фиксирует удаление и отдельно записывает полный неизменный снимок этого дня. Какие свойства есть у операций над содержимым таблицы? Отметь все верные утверждения.
explanation: A повторно добавляет строки. B воспроизводит один снимок, но после первого подтверждения при сбое оставит пустой день.
options:
- id: '0'
  text: A атомарно
- id: '1'
  text: A идемпотентно
- id: '2'
  text: B идемпотентно при успешном повторе
- id: '3'
  text: B атомарно
correct:
- '0'
- '2'
pool: practice
family: d2-s1-idem-atomic-multi
revision: 2
~~~

~~~ml
kind: task
id: d2-s1-rollback
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: В таблице t до BEGIN было 7 строк. Внутри одной транзакции удалены 3 строки и добавлены 2. Следующая вставка не прошла, выполнен ROLLBACK. Сколько строк осталось в t?
explanation: Отменены и удаление, и две успешные вставки.
expected: '7'
pool: practice
family: d2-s1-rollback
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-rollback-fix
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `load_values(old, batch)` загружает список целых чисел old в SQLite, затем заменяет его списком batch из целых чисел и возможных None. При любом None в batch сохрани весь old. При успехе оставь только batch. Верни итоговые числа по возрастанию.

  ```python
  def load_values(old, batch):
      import sqlite3
      db = sqlite3.connect(":memory:")
      db.execute("CREATE TABLE t(v INTEGER NOT NULL)")
      db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in old])
      db.commit()
      db.execute("BEGIN")
      try:
          db.execute("DELETE FROM t")
          db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in batch])
          db.commit()
      except sqlite3.IntegrityError:
          db.commit()
      result = [r[0] for r in db.execute("SELECT v FROM t ORDER BY v")]
      db.close()
      return result
  ```
explanation: Фиксация в обработчике ошибки сохраняла удаление и успешный префикс пакета.
solution: |-
  def load_values(old, batch):
      import sqlite3
      db = sqlite3.connect(":memory:")
      db.execute("CREATE TABLE t(v INTEGER NOT NULL)")
      db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in old])
      db.commit()
      db.execute("BEGIN")
      try:
          db.execute("DELETE FROM t")
          db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in batch])
          db.commit()
      except sqlite3.IntegrityError:
          db.rollback()
      result = [r[0] for r in db.execute("SELECT v FROM t ORDER BY v")]
      db.close()
      return result
starter: |-
  def load_values(old, batch):
      import sqlite3
      db = sqlite3.connect(":memory:")
      db.execute("CREATE TABLE t(v INTEGER NOT NULL)")
      db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in old])
      db.commit()
      db.execute("BEGIN")
      try:
          db.execute("DELETE FROM t")
          db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in batch])
          db.commit()
      except sqlite3.IntegrityError:
          db.commit()
      result = [r[0] for r in db.execute("SELECT v FROM t ORDER BY v")]
      db.close()
      return result
check:
  kind: calls
  function: load_values
  cases:
  - calls:
    - args:
      - - 4
        - 1
      - - 2
        - null
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 1
      - 4
  - calls:
    - args:
      - - 1
      - - 0
        - 2
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 0
      - 2
  - calls:
    - args:
      - - 5
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
pool: practice
family: d2-s1-rollback-fix
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-partition-tx-code
family: d2-s1-partition-tx-code
revision: 1
skill: etl_elt_pandas
type: code
pool: practice
difficulty: 3
prompt: |-
  Напиши с нуля функцию `overwrite_partition_atomic(existing_rows, target_day, new_rows)`, которая выполняет атомарную перезапись партиции за дату `target_day` в `sqlite3` (`:memory:`).

  Вход:
  - `existing_rows` — список троек `[day, client_id, amount]`;
  - `target_day` — строка с датой, например `"2025-10-03"`;
  - `new_rows` — список троек `[day, client_id, amount]` для новой версии партиции (среди них может попасться битая строка с `amount = None`).

  Требования:
  1. Создай таблицу `daily_features (day TEXT NOT NULL, client_id INTEGER NOT NULL, amount INTEGER NOT NULL)` и загрузи `existing_rows` (зафиксируй через `commit()`).
  2. Открой транзакцию (`BEGIN`), удали старые строки за `target_day` (`DELETE FROM daily_features WHERE day = ?`) и вставь `new_rows`.
  3. Если вставка прошла без ошибок — зафиксируй транзакцию (`COMMIT`). Если возникла ошибка (например, `sqlite3.IntegrityError` из-за `amount = None`) — откати транзакцию (`ROLLBACK`), чтобы старая партиция за `target_day` сохранилась целиком.
  4. Верни все строки из `daily_features` как список `[day, client_id, amount]`, отсортированный по `day`, затем по `client_id`.

  Даты в формате YYYY-MM-DD, идентификаторы и суммы целые, кроме возможного None в новой сумме. Ключи (day, client_id) в каждом списке уникальны. Все новые строки принадлежат target_day. Пустая замена удаляет только этот день. Сортировка по обоим полям возрастающая.
starter: |
  # Напишите решение здесь


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s1-partition-tx-code/
      import json
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      existing_rows = json.loads((data_dir / "existing.json").read_text(encoding="utf-8"))
      new_rows = json.loads((data_dir / "new_rows.json").read_text(encoding="utf-8"))
      print("existing_rows:", existing_rows)
      print("new_rows:", new_rows)
      # Раскомментируйте после реализации функции:
      # print(overwrite_partition_atomic(existing_rows, "2025-10-03", new_rows))
solution: |
  def overwrite_partition_atomic(existing_rows, target_day, new_rows):
      import sqlite3

      conn = sqlite3.connect(":memory:")
      cur = conn.cursor()
      cur.execute(
          """
          CREATE TABLE daily_features (
              day TEXT NOT NULL,
              client_id INTEGER NOT NULL,
              amount INTEGER NOT NULL
          )
          """
      )
      cur.executemany(
          "INSERT INTO daily_features (day, client_id, amount) VALUES (?, ?, ?)",
          existing_rows,
      )

      conn.commit()
      cur.execute("BEGIN")
      try:
          cur.execute("DELETE FROM daily_features WHERE day = ?", (target_day,))
          cur.executemany(
              "INSERT INTO daily_features (day, client_id, amount) VALUES (?, ?, ?)",
              new_rows,
          )
          cur.execute("COMMIT")
      except sqlite3.IntegrityError:
          cur.execute("ROLLBACK")

      rows = [
          [r[0], int(r[1]), int(r[2])]
          for r in cur.execute(
              "SELECT day, client_id, amount FROM daily_features ORDER BY day, client_id"
          ).fetchall()
      ]
      conn.close()
      return rows
check:
  kind: calls
  function: overwrite_partition_atomic
  cases:
  - calls:
    - args:
      - - - '2025-10-02'
          - 1
          - 500
        - - '2025-10-03'
          - 1
          - 100
        - - '2025-10-03'
          - 2
          - 200
      - '2025-10-03'
      - - - '2025-10-03'
          - 1
          - 999
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - '2025-10-02'
        - 1
        - 500
      - - '2025-10-03'
        - 1
        - 999
  - calls:
    - args:
      - - - '2025-10-02'
          - 1
          - 500
        - - '2025-10-03'
          - 1
          - 100
        - - '2025-10-03'
          - 2
          - 200
      - '2025-10-03'
      - - - '2025-10-03'
          - 1
          - 999
        - - '2025-10-03'
          - 2
          - null
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - '2025-10-02'
        - 1
        - 500
      - - '2025-10-03'
        - 1
        - 100
      - - '2025-10-03'
        - 2
        - 200
  - calls:
    - args:
      - - - '2025-01-02'
          - 1
          - 5
        - - '2025-01-01'
          - 2
          - 9
      - '2025-01-02'
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - '2025-01-01'
        - 2
        - 9
  - calls:
    - args:
      - []
      - '2025-01-03'
      - - - '2025-01-03'
          - 3
          - 5
        - - '2025-01-03'
          - 1
          - 0
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - '2025-01-03'
        - 1
        - 0
      - - '2025-01-03'
        - 3
        - 5
explanation: Первый commit сохраняет исходные данные. Удаление и вставки выполняются после BEGIN. Если даже последняя запись нарушит NOT NULL, ROLLBACK отменит и успешные вставки, и удаление. Пустая замена завершается штатно.
hints:
- Зафиксируй исходные строки до BEGIN.
- Проверь, что откат охватывает и удаление.
~~~

#### 2.3. Как не загружать лишние поля

Снова возьмём CSV из 2.1. Допустим, у каждой записи есть длинный комментарий. Даже если удалить его после чтения, при загрузке он уже занимал память.

##### usecols

Список usecols указывает, какие поля сохранить в DataFrame. Парсер CSV всё равно разбирает границы полей. Порядок в списке не задаёт порядок выхода.

```python
import io
import pandas as pd
text = "id,v,note\n1,4,ok\n2,6,no\n"
df = pd.read_csv(io.StringIO(text), usecols=["v","id"])
```

| Вход или состояние до шага | После шага |
|---|---|
| id, v, note | id, v |

~~~ml
kind: task
id: d2-s1-usecols-single
skill: etl_elt_pandas
type: single
difficulty: 1
prompt: В CSV заголовок `id,v,note` и две полные строки. Каковы размеры результата `pd.read_csv(io.StringIO(text), usecols=["v"])` в формате строки × столбцы?
explanation: Список ограничивает только набор столбцов.
options:
- id: '0'
  text: 1 × 3
- id: '1'
  text: 2 × 1
- id: '2'
  text: 2 × 3
correct:
- '1'
pool: practice
family: d2-s1-usecols-single
revision: 3
~~~

##### Порядок столбцов

Индексация списком задаёт нужную последовательность явно. Свойство columns содержит имена.

```python
df = df[["v","id"]]
print(list(df.columns))
```

| Вход или состояние до шага | После шага |
|---|---|
| id, v | v, id |

~~~ml
kind: task
id: d2-s1-column-order
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: CSV имеет заголовок `a,b,c` и строку `1,2,3`. После `df=pd.read_csv(io.StringIO(text),usecols=["c","a"])` выполнили `print(df[["c","a"]].columns[0])`. Введи напечатанное имя.
explanation: Последняя индексация ставит c на первое место.
expected: c
pool: practice
family: d2-s1-column-order
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-select-fields
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `select_fields(text, cols)` читает текст CSV с заголовком через pandas и usecols. Верни [имена, число строк], где имена — список отобранных полей в порядке cols. Имена в cols различны и существуют.

  ```python
  def select_fields(text, cols):
      import io, pandas as pd
      df = pd.read_csv(io.StringIO(text), usecols=cols)
      return [list(df.columns), len(df)]
  ```
explanation: Для заданного порядка достаточно повторно выбрать столбцы в готовой таблице.
solution: |-
  def select_fields(text, cols):
      import io, pandas as pd
      df = pd.read_csv(io.StringIO(text), usecols=cols)
      return [list(df[cols].columns), len(df)]
starter: |-
  def select_fields(text, cols):
      import io, pandas as pd
      df = pd.read_csv(io.StringIO(text), usecols=cols)
      return [list(df.columns), len(df)]
check:
  kind: calls
  function: select_fields
  cases:
  - calls:
    - args:
      - |
        a,b,c
        1,2,3
      - - c
        - a
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - c
        - a
      - 1
  - calls:
    - args:
      - |
        a,b
      - - b
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - b
      - 0
pool: practice
family: d2-s1-select-fields
revision: 1
~~~

##### Строки без индекса

При обходе пар индекс pandas лишний. Параметр index=False у itertuples убирает его из каждого кортежа.

```python
for v, ident in df.itertuples(index=False):
    print(v,ident)
```

| Вход или состояние до шага | После шага |
|---|---|
| Столбцы v, id | 4 и 1, затем 6 и 2 |

~~~ml
kind: task
id: d2-s1-read-pairs
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напишите с нуля функцию `pairs(text, left, right)`. Из CSV-текста с заголовком прочитай через pandas и usecols только два указанных разных целочисленных поля без пропусков. Верни список пар [left, right] в порядке строк. Если строк нет, верни [].
explanation: Порядок выбирается до обхода. index=False исключает служебный индекс строки.
solution: |-
  def pairs(text, left, right):
      import io, pandas as pd
      df = pd.read_csv(io.StringIO(text), usecols=[left,right])
      return [[int(a),int(b)] for a,b in df[[left,right]].itertuples(index=False)]
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: pairs
  cases:
  - calls:
    - args:
      - |
        v,z,k
        2,a,1
        4,b,3
      - k
      - v
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 1
        - 2
      - - 3
        - 4
  - calls:
    - args:
      - |
        a,b
      - a
      - b
      save: result
    assertions:
    - op: eq
      left: result
      value: []
pool: practice
family: d2-s1-read-pairs
revision: 1
~~~

#### 2.4. Типы и память

Убрали комментарий. Но номер 001 всё ещё можно испортить, если прочитать его как число. Тип столбца (dtype) определяет представление значений и допустимые операции.

##### dtype

Тип задают по имени столбца. Строковый string сохраняет ведущие нули. Целый int32 занимает 4 байта на значение и подходит только для целых от −2147483648 до 2147483647 без пропусков.

```python
text = "code,n\n001,8\n007,9\n"
df = pd.read_csv(io.StringIO(text), dtype={"code":"string","n":"int32"})
```

| Вход или состояние до шага | После шага |
|---|---|
| 001 и 007 | Строковые коды сохраняют нули |

~~~ml
kind: task
id: d2-s1-leading
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: CSV содержит заголовок code и строки 007 и 010. Какое первое значение кода прочтёт `pd.read_csv(io.StringIO(text),dtype={"code":"string"})`? Введи без кавычек.
explanation: Строка не преобразуется в целое число.
expected: '007'
pool: practice
family: d2-s1-leading
revision: 1
~~~

##### category

Категориальный тип хранит словарь разных значений и код на строку. При малом числе повторяющихся меток это часто экономит память. При почти уникальных значениях сам словарь может стоить дороже.

```python
s = pd.read_csv(io.StringIO("s\nok\nok\nbad\n"),dtype={"s":"category"})["s"]
print(list(s.cat.categories))
```

| Вход или состояние до шага | После шага |
|---|---|
| 3 строки | Словарь bad, ok |

~~~ml
kind: task
id: d2-s1-category-single
skill: etl_elt_pandas
type: single
difficulty: 1
prompt: Миллион записей содержат status с тремя текстовыми значениями и уникальный текстовый order_id. Для какого поля стоит первым проверить экономию памяти от category?
explanation: Число меток status мало относительно длины. Для уникальных ключей стоимость словаря может превысить выигрыш.
options:
- id: '0'
  text: order_id
- id: '1'
  text: status
- id: '2'
  text: Одинаковый приоритет
correct:
- '1'
pool: practice
family: d2-s1-category-single
revision: 3
~~~

##### Проверка памяти

memory_usage с deep=True оценивает объём данных столбца, включая содержимое объектов. index=False исключает индекс. Это не пик памяти всего процесса.

```python
print(s.memory_usage(index=False, deep=True))
```

| Вход или состояние до шага | После шага |
|---|---|
| Серия s | Оценка в байтах зависит от версии |

~~~ml
kind: task
id: d2-s1-codes
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `codes(text)` читает через pandas текст CSV с полем code из цифр без пропусков. Верни список исходных строковых кодов с ведущими нулями в порядке файла.

  ```python
  def codes(text):
      import io, pandas as pd
      return list(pd.read_csv(io.StringIO(text), dtype={"code":"int32"})["code"])
  ```
explanation: Преобразование в число уничтожает формат кода при чтении.
solution: |-
  def codes(text):
      import io, pandas as pd
      return list(pd.read_csv(io.StringIO(text), dtype={"code":"string"})["code"])
starter: |-
  def codes(text):
      import io, pandas as pd
      return list(pd.read_csv(io.StringIO(text), dtype={"code":"int32"})["code"])
check:
  kind: calls
  function: codes
  cases:
  - calls:
    - args:
      - |
        code
        007
        7
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - '007'
      - '7'
  - calls:
    - args:
      - |
        code
      save: result
    assertions:
    - op: eq
      left: result
      value: []
pool: practice
family: d2-s1-codes
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-categories
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напишите с нуля функцию `labels(text, col)`. Прочитай указанное поле CSV-текста как category в pandas. Метки — непустые строчные латинские слова без пропусков. Верни список различных меток в алфавитном порядке.
explanation: Словарь категорий уже содержит по одной записи на метку.
solution: |-
  def labels(text, col):
      import io, pandas as pd
      s = pd.read_csv(io.StringIO(text),dtype={col:"category"})[col]
      return sorted(s.cat.categories)
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: labels
  cases:
  - calls:
    - args:
      - |
        s
        z
        a
        z
      - s
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - a
      - z
  - calls:
    - args:
      - |
        i,t
        1,ok
      - t
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - ok
  - calls:
    - args:
      - |
        s
      - s
      save: result
    assertions:
    - op: eq
      left: result
      value: []
pool: practice
family: d2-s1-categories
revision: 1
~~~

#### 2.5. Чтение по частям

Даже два компактных столбца могут не поместиться в оперативной памяти (RAM). Чанк — порция строк. Если принять его, обновить итог и отпустить, размер файла перестаёт определять объём одновременно хранимых таблиц.

##### chunksize

Положительное число задаёт максимум строк данных на порцию. Вместо целой таблицы получаем объект для последовательного чтения. Последняя часть может быть короче.

```python
text = "v\n2\n4\n7\n"
with pd.read_csv(io.StringIO(text), chunksize=2) as reader:
    for chunk in reader:
        print(len(chunk))
```

| Вход или состояние до шага | После шага |
|---|---|
| 3 строки | 2, затем 1 |

~~~ml
kind: image
id: d2-fig-6
src: assets/day-02/ram-chunks.svg
alt: Что остаётся после обработки. Список всех порций → Все прочитанные строки Одна сумма → Текущая порция и итог Суммы по ключам → Порция и данные всех групп
caption: Для групп память растёт с числом разных ключей. На пике нужны ещё временные объекты.
~~~

~~~ml
kind: task
id: d2-s1-chunk-ram-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: В файле 50 ГБ. Обработчик по условию удерживает ровно один готовый блок данных размером 1 ГБ, затем удаляет его перед следующим. Сколько ГБ занимают одновременно удерживаемые готовые блоки на пике? Не учитывай буферы и итоги. Введи число.
explanation: Это модель хранения блоков. Реальный chunksize измеряется в строках, а объём распакованных данных отличается от размера CSV.
expected: '1'
pool: practice
family: d2-s1-chunk-ram-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-s1-tail
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: CSV содержит 11 записей плюс заголовок. Читаем через pandas с chunksize=4. Сколько записей будет в последнем чанке?
explanation: После двух полных порций остаются три записи.
expected: '3'
pool: practice
family: d2-s1-tail
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-sizes
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `sizes(text,n)` получает текст CSV с заголовком и положительный размер порции. Верни список размеров непустых чанков pandas по порядку, без строки заголовка.

  ```python
  def sizes(text, n):
      import io, pandas as pd
      with pd.read_csv(io.StringIO(text), chunksize=n) as reader:
          return [n for c in reader if len(c)]
  ```
explanation: Размер последнего блока надо измерять. Он может быть меньше n.
solution: |-
  def sizes(text, n):
      import io, pandas as pd
      with pd.read_csv(io.StringIO(text), chunksize=n) as reader:
          return [len(c) for c in reader if len(c)]
starter: |-
  def sizes(text, n):
      import io, pandas as pd
      with pd.read_csv(io.StringIO(text), chunksize=n) as reader:
          return [n for c in reader if len(c)]
check:
  kind: calls
  function: sizes
  cases:
  - calls:
    - args:
      - |
        i
        1
        2
        3
      - 2
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 2
      - 1
  - calls:
    - args:
      - |
        i
      - 3
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - |
        i
        5
      - 1
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - 1
pool: practice
family: d2-s1-sizes
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-chunk-total
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напишите с нуля функцию `chunk_total(text, col, n)`. В CSV-тексте с заголовком есть целочисленное поле col без пропусков. Прочитай только его через pandas порциями по n строк (n > 0). Верни общую сумму, для пустого набора 0. Не храни предыдущие порции.
explanation: Общая сумма складывается из сумм любой разбивки. В этой задаче исходная строка уже находится в памяти.
solution: |-
  def chunk_total(text, col, n):
      import io, pandas as pd
      total = 0
      with pd.read_csv(io.StringIO(text), usecols=[col], chunksize=n) as reader:
          for chunk in reader:
              total += int(chunk[col].sum())
      return total
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: chunk_total
  cases:
  - calls:
    - args:
      - |
        v,x
        1,a
        2,b
        -5,c
      - v
      - 2
      save: result
    assertions:
    - op: eq
      left: result
      value: -2
  - calls:
    - args:
      - |
        x
      - x
      - 1
      save: result
    assertions:
    - op: eq
      left: result
      value: 0
  - calls:
    - args:
      - |
        x
        5
      - x
      - 4
      save: result
    assertions:
    - op: eq
      left: result
      value: 5
pool: practice
family: d2-s1-chunk-total
revision: 1
~~~

#### 2.6. Среднее по потоку

Среднее из 1.6 теперь нужно получить без общей таблицы. В первой порции 100, во второй 5 и 5. Среднее двух средних равно 52,5. Но тогда единственная сотня получает половину веса вместо трети.

##### Достаточные итоги

Сохраним сумму и число заполненных наблюдений. agg вычисляет несколько агрегатов для каждой группы. count пропускает отсутствующие значения.

```python
df = pd.read_csv(io.StringIO("k,v\nA,5\nA,5\nB,\n"))
stats = df.groupby("k")["v"].agg(["sum","count"])
```

| Вход или состояние до шага | После шага |
|---|---|
| A: 5, 5 и B: пропуск | A: (10,2), B: (0,0) |

~~~ml
kind: task
id: d2-s1-mean-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: |
  Группа `B` встречается в двух чанках.

  Чанк 1 содержит одно значение: `10`.
  Чанк 2 содержит три значения: `2`, `2`, `2`.

  Если считать правильно, через накопление `sum` и `count`, чему равно итоговое среднее по группе `B`? Введи одно число.
expected: '4'
explanation: |
  Общая сумма равна `10 + 2 + 2 + 2 = 16`, общее число строк равно `4`, поэтому среднее равно `16 / 4 = 4`.
pool: practice
family: d2-s1-mean-predict
revision: 2
~~~

##### Объединение итогов

iterrows выдаёт ключ индекса и строку. Здесь индексом служит группа. Храним два числа на ключ до завершения потока.

```python
sums, counts = {"A":100}, {"A":1}
for k,row in stats.iterrows():
    sums[k] = sums.get(k,0) + float(row["sum"])
    counts[k] = counts.get(k,0) + int(row["count"])
print({k:round(sums[k]/counts[k],2) for k in sums if counts[k]})
```

| Вход или состояние до шага | После шага |
|---|---|
| A: (100,1) плюс (10,2) | A: 110 / 3 ≈ 36,67. B пока без среднего |

~~~ml
kind: task
id: d2-s1-non-null
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: У группы X два чанка со значениями [0, пропуск] и [6, 3]. Введи среднее по заполненным числам без десятичных знаков.
explanation: У нуля есть вес. Сумма 9, число наблюдений 3.
expected: '3'
pool: practice
family: d2-s1-non-null
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-stream-mean-fix
skill: etl_elt_pandas
type: code
pool: practice
difficulty: 1
prompt: |-
  Функция `stream_mean(chunk_texts, group_col, value_col)` получает список `chunk_texts`. Каждый элемент списка — это текст CSV-чанка с заголовком.

  group_col и value_col задают имена столбцов группы и числового значения. Используй pandas. Функция должна вернуть словарь `{группа: среднее}`, округлённый до 2 знаков после запятой.

  Среднее нужно считать по всем строкам всех чанков вместе, а не как среднее от средних по чанкам.

  Пример для `group_col = "grp"`, `value_col = "val"`:
  - чанк 1: группа `A` со значением `100`
  - чанк 2: группа `A` со значениями `5` и `5`
  - правильный ответ: `{"A": 36.67}`

  В стартовом файле допущена ошибка — найдите и исправьте её.

  Ключи — одиночные латинские буквы без пропусков. Столбцы различны. Числа могут быть нулевыми, отрицательными или пропущенными (пустое поле). Игнорируй пропуски, исключи группы без чисел, при отсутствии групп верни {}. Округление — Python round(x, 2). Чанк может содержать один заголовок.

  ```python
  def stream_mean(chunk_texts, group_col, value_col):
      import io
      import pandas as pd
      sums = {}
      counts = {}
      for text in chunk_texts:
          df = pd.read_csv(io.StringIO(text))
          means = df.groupby(group_col)[value_col].mean()
          for key, value in means.items():
              sums[key] = sums.get(key, 0.0) + float(value)
              counts[key] = counts.get(key, 0) + 1
      return {k: round(sums[k] / counts[k], 2) for k in sums}
  ```
explanation: |-
  Ошибка в стартовой версии: она считает среднее отдельно по каждому чанку, а потом усредняет эти средние.
  Это неверно, если в чанках разное число строк.

  Нужно на каждом чанке считать `sum` и `count` по группам, копить их в общих словарях и делить только в конце.

  При нулевом count среднего нет. Исключаем такой ключ только после обработки последнего чанка.
hints:
- Сравни размеры групп в двух порциях.
starter: |
  def stream_mean(chunk_texts, group_col, value_col):
      import io
      import pandas as pd
      sums = {}
      counts = {}
      for text in chunk_texts:
          df = pd.read_csv(io.StringIO(text))
          means = df.groupby(group_col)[value_col].mean()
          for key, value in means.items():
              sums[key] = sums.get(key, 0.0) + float(value)
              counts[key] = counts.get(key, 0) + 1
      return {k: round(sums[k] / counts[k], 2) for k in sums}


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s1-stream-mean-fix/
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      chunks = [
          (data_dir / "chunk_1.csv").read_text(encoding="utf-8"),
          (data_dir / "chunk_2.csv").read_text(encoding="utf-8"),
      ]
      print(stream_mean(chunks, "grp", "val"))
solution: |
  def stream_mean(chunk_texts, group_col, value_col):
      import io
      import pandas as pd

      sums = {}
      counts = {}

      for text in chunk_texts:
          df = pd.read_csv(io.StringIO(text))
          stats = df.groupby(group_col)[value_col].agg(["sum", "count"])

          for key, row in stats.iterrows():
              sums[key] = sums.get(key, 0.0) + float(row["sum"])
              counts[key] = counts.get(key, 0) + int(row["count"])

      return {k: round(sums[k] / counts[k], 2) for k in sums if counts[k]}
check:
  kind: calls
  function: stream_mean
  cases:
  - calls:
    - args:
      - - |
          grp,val
          A,100
        - |
          grp,val
          A,5
          A,5
      - grp
      - val
      save: res
    assertions:
    - op: eq
      left: res
      value:
        A: 36.67
  - calls:
    - args:
      - - |
          grp,val
          B,10
        - |
          grp,val
          B,2
          B,2
          B,2
      - grp
      - val
      save: res
    assertions:
    - op: eq
      left: res
      value:
        B: 4.0
  - calls:
    - args:
      - - |
          key,x
          X,
          B,0
          A,
        - |
          key,x
          B,-3
          A,8
          X,
      - key
      - x
      save: result
    assertions:
    - op: eq
      left: result
      value:
        B: -1.5
        A: 8.0
  - calls:
    - args:
      - []
      - key
      - x
      save: result
    assertions:
    - op: eq
      left: result
      value: {}
  - calls:
    - args:
      - - |
          key,x
      - key
      - x
      save: result
    assertions:
    - op: eq
      left: result
      value: {}
  - calls:
    - args:
      - - |
          key,x
          X,
      - key
      - x
      save: result
    assertions:
    - op: eq
      left: result
      value: {}
family: d2-s1-stream-mean-fix
revision: 2
~~~

~~~ml
kind: task
id: d2-s1-combine
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напишите с нуля функцию `combine(parts)`. Вход — список пар [сумма, число заполненных значений] для одной группы. Счётчики неотрицательны, при нуле сумма 0. Верни общее среднее через round(x, 2) или None при отсутствии чисел.
explanation: Складываются числители и знаменатели, включая нулевые порции.
solution: |-
  def combine(parts):
      n = sum(c for s,c in parts)
      return round(sum(s for s,c in parts)/n,2) if n else None
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: combine
  cases:
  - calls:
    - args:
      - - - 7
          - 1
        - - 9
          - 2
      save: result
    assertions:
    - op: eq
      left: result
      value: 5.33
  - calls:
    - args:
      - - - 0
          - 0
      save: result
    assertions:
    - op: eq
      left: result
      value: null
  - calls:
    - args:
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: null
  - calls:
    - args:
      - - - 0
          - 2
        - - 9
          - 1
      save: result
    assertions:
    - op: eq
      left: result
      value: 3
pool: practice
family: d2-s1-combine
revision: 1
~~~

#### 2.7. Проверка соединений в pandas

Вернёмся к размножению из 1.8. У таблицы итогов должен быть один ключ на клиента. Проверим это требование в момент соединения.

##### merge

Метод merge сопоставляет строки по столбцу on. how="left" сохраняет левую сторону. В pandas пропущенные ключи могут совпасть друг с другом. В SQL равенство с NULL такую пару не даёт.

```python
left = pd.DataFrame({"id":[1,2]})
right = pd.DataFrame({"id":[1,1],"v":[4,5]})
print(left.merge(right,on="id",how="left"))
```

| Вход или состояние до шага | После шага |
|---|---|
| Ключи 1, 2 и 1, 1 | Три строки с ключами 1, 1, 2 |

~~~ml
kind: task
id: d2-s1-merge-size
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: У L ключи id равны [2,2,3], у R — [2,2,2]. Сколько строк в `L.merge(R,on="id",how="left")`?
explanation: Две строки слева находят по три пары, третья сохраняется один раз.
expected: '7'
pool: practice
family: d2-s1-merge-size
revision: 1
~~~

##### validate

Параметр проверяет уникальность ключей до выдачи результата. one_to_one требует уникальности с обеих сторон. one_to_many проверяет левую, many_to_one — правую. При нарушении возникает исключение MergeError.

```python
print(left.merge(right,on="id",how="left",validate="one_to_many"))
```

| Вход или состояние до шага | После шага |
|---|---|
| Слева два разных ключа | Разрешены повторы справа |

~~~ml
kind: task
id: d2-s1-validate-single
skill: etl_elt_pandas
type: single
difficulty: 1
prompt: В clients три уникальных client_id 1, 2, 3. В orders ключи client_id равны 1, 1, 2. Что даст `clients.merge(orders,on="client_id",how="left",validate="one_to_one")`?
explanation: Ключ 1 повторяется справа. Проверка не удаляет повторы.
options:
- id: '0'
  text: Три строки
- id: '1'
  text: Ошибка MergeError
- id: '2'
  text: Четыре строки
correct:
- '1'
pool: practice
family: d2-s1-validate-single
revision: 3
~~~

##### Именованные итоги

В agg можно задать имя результата и пару из поля и агрегата.

```python
totals = right.groupby("id",as_index=False).agg(n=("v","count"), total=("v","sum"))
m = left.merge(totals,on="id",how="left",validate="one_to_one")
```

| Вход или состояние до шага | После шага |
|---|---|
| У ключа 1 два числа | Для 1 итог (2,9), для 2 пропуски |

##### Подстановка нулей

fillna заменяет пропуски. Здесь мы знаем, что у отсутствующей группы нет записей. Для неизвестного измерения это было бы неверно.

```python
m["n"] = m["n"].fillna(0)
```

| Вход или состояние до шага | После шага |
|---|---|
| 2 и пропуск | 2 и 0 |

##### Преобразование типа

astype(int) переводит заполненные целочисленные счётчики в целый тип. Если пропуски ещё есть, промежуточный тип pandas `Int64` с заглавной I позволяет сохранить их до подстановки нулей. Булевы значения превращаются в 1 и 0. Метод notna отмечает заполненные значения.

```python
m["n"] = m["n"].astype(int)
print(m["total"].notna().astype(int))
```

| Вход или состояние до шага | После шага |
|---|---|
| 9 и пропуск в total | 1 и 0 |

##### Сортировка

sort_values упорядочивает строки по указанному полю.

```python
m = m.sort_values("id")
```

| Вход или состояние до шага | После шага |
|---|---|
| Ключи таблицы | Сначала 1, затем 2 |

~~~ml
kind: task
id: d2-s1-merge-validate-code
family: d2-s1-merge-validate-code
revision: 2
skill: etl_elt_pandas
type: code
pool: practice
difficulty: 1
prompt: |-
  Функция `safe_client_orders_merge(clients_csv, orders_csv)` получает две CSV-строки:
  - `clients_csv` со столбцами `client_id,name`;
  - `orders_csv` со столбцами `order_id,client_id,amount_kopecks`.

  Нужно вернуть отсортированный по `client_id` список `[client_id, n_orders, total_amount]` для **всех** клиентов из `clients_csv` (для клиентов без заказов — `0` и `0`).

  В стартовом файле допущена ошибка — найдите и исправьте её. Используйте pandas.

  Соединяй по client_id. Ключ клиента уникален в clients, номер заказа — в orders. Повторение client_id в orders допустимо. Ключи целые без пропусков. n_orders — число заказов, total_amount — сумма amount_kopecks. Суммы — целые копейки. Заказы с неизвестным клиентом пропусти. Файл может содержать только заголовок. Сохрани проверку one_to_one для соединения итогов. Сортировка по возрастанию.

  ```python
  def safe_client_orders_merge(clients_csv, orders_csv):
      import io
      import pandas as pd

      clients = pd.read_csv(io.StringIO(clients_csv))
      orders = pd.read_csv(io.StringIO(orders_csv))
      merged = clients.merge(orders, on="client_id", how="left", validate="one_to_one")
      merged["n_orders"] = merged["order_id"].notna().astype(int)
      merged["total_amount"] = merged["amount_kopecks"].astype("Int64").fillna(0).astype(int)
      merged = merged.sort_values("client_id")
      return [
          [int(r.client_id), int(r.n_orders), int(r.total_amount)]
          for r in merged.itertuples()
      ]
  ```
starter: |
  def safe_client_orders_merge(clients_csv, orders_csv):
      import io
      import pandas as pd

      clients = pd.read_csv(io.StringIO(clients_csv))
      orders = pd.read_csv(io.StringIO(orders_csv))
      merged = clients.merge(orders, on="client_id", how="left", validate="one_to_one")
      merged["n_orders"] = merged["order_id"].notna().astype(int)
      merged["total_amount"] = merged["amount_kopecks"].astype("Int64").fillna(0).astype(int)
      merged = merged.sort_values("client_id")
      return [
          [int(r.client_id), int(r.n_orders), int(r.total_amount)]
          for r in merged.itertuples()
      ]


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s1-merge-validate-code/
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      clients_csv = (data_dir / "clients.csv").read_text(encoding="utf-8")
      orders_csv = (data_dir / "orders.csv").read_text(encoding="utf-8")
      print(safe_client_orders_merge(clients_csv, orders_csv))
solution: |
  def safe_client_orders_merge(clients_csv, orders_csv):
      import io
      import pandas as pd

      clients = pd.read_csv(io.StringIO(clients_csv))
      orders = pd.read_csv(io.StringIO(orders_csv))
      agg = orders.groupby("client_id", as_index=False).agg(
          n_orders=("order_id", "count"),
          total_amount=("amount_kopecks", "sum"),
      )
      merged = clients.merge(agg, on="client_id", how="left", validate="one_to_one")
      merged["n_orders"] = merged["n_orders"].astype("Int64").fillna(0).astype(int)
      merged["total_amount"] = merged["total_amount"].astype("Int64").fillna(0).astype(int)
      merged = merged.sort_values("client_id")
      return [
          [int(r.client_id), int(r.n_orders), int(r.total_amount)]
          for r in merged.itertuples()
      ]
check:
  kind: calls
  function: safe_client_orders_merge
  cases:
  - calls:
    - args:
      - |
        client_id,name
        1,Ирина
        2,Лев
        5,Сергей
      - |
        order_id,client_id,amount_kopecks
        1,1,55000
        2,1,100000
        4,2,19999
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 2
        - 155000
      - - 2
        - 1
        - 19999
      - - 5
        - 0
        - 0
  - calls:
    - args:
      - |
        client_id,name
        1,Ирина
      - |
        order_id,client_id,amount_kopecks
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 0
        - 0
  - calls:
    - args:
      - |
        client_id,name
        3,A
        1,B
      - |
        order_id,client_id,amount_kopecks
        1,9,5
        2,3,0
        3,3,7
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 1
        - 0
        - 0
      - - 3
        - 2
        - 7
  - calls:
    - args:
      - |
        client_id,name
      - |
        order_id,client_id,amount_kopecks
        1,1,7
      save: result
    assertions:
    - op: eq
      left: result
      value: []
explanation: |
  Предварительная агрегация `orders.groupby("client_id", as_index=False)` делает `client_id` уникальным в правой таблице. После этого `merge(..., how="left", validate="one_to_one")` проходит без ошибок и сохраняет клиентов без заказов.
hints:
- Сколько строк приходится на правый ключ?
~~~

##### Таблица из пар

Если в списке нет заголовка, передай имена полей через columns.

```python
pairs_df = pd.DataFrame([[3,8]],columns=["event","owner"])
```

| Вход или состояние до шага | После шага |
|---|---|
| Пара [3,8] | event = 3, owner = 8 |

~~~ml
kind: task
id: d2-s1-merge-events
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: Напишите с нуля функцию `attach(events, owners)`. Списки пар целых чисел [event_id, client_id] и [client_id, tier]. Ключи событий уникальны, клиенты в owners уникальны. Через left merge pandas с проверкой many_to_one верни пары [event_id, tier] по возрастанию event_id. Неизвестный уровень замени на −1. Списки могут быть пустыми.
explanation: Уникальность требуется справа, а повторение клиента слева естественно для журнала.
solution: |-
  def attach(events, owners):
      import pandas as pd
      events_df = pd.DataFrame(events,columns=["event_id","client_id"])
      info = pd.DataFrame(owners,columns=["client_id","tier"])
      m = events_df.merge(info,on="client_id",how="left",validate="many_to_one")
      m = m.sort_values("event_id")
      return [[int(r.event_id), -1 if pd.isna(r.tier) else int(r.tier)] for r in m.itertuples()]
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: attach
  cases:
  - calls:
    - args:
      - - - 4
          - 1
        - - 2
          - 1
        - - 3
          - 8
      - - - 1
          - 0
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 2
        - 0
      - - 3
        - -1
      - - 4
        - 0
  - calls:
    - args:
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
  - calls:
    - args:
      - - - 1
          - 7
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 1
        - -1
pool: practice
family: d2-s1-merge-events
revision: 1
~~~

#### 2.8. Какие данные приходится читать

В CSV даже при usecols надо найти границы строк и полей. Parquet — колоночный формат. Внутри группы строк значения каждого столбца лежат в отдельном блоке. Метаданные описывают схему и расположение блоков.

##### Проекция

Проекция — выбор нужных полей. Движок может пропустить блоки остальных полей. Смоделируем выбор обычными списками без чтения настоящего Parquet.

```python
columns = ["id","note","v"]
needed = {"id","v"}
print([c for c in columns if c in needed])
```

| Вход или состояние до шага | После шага |
|---|---|
| id, note, v | id, v |

~~~ml
kind: image
id: d2-fig-7
src: assets/day-02/parquet.svg
alt: Выбор двух полей из десяти. CSV с usecols → Разбор строк, выход из 2 полей Parquet · выбор полей → Можно пропустить 8 блоков Дополнительный фильтр → Может понадобиться третье поле
caption: Индекс, метаданные, фильтры, сжатие и буферизация влияют на объём реального чтения.
~~~

~~~ml
kind: task
id: d2-s1-parquet-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: Parquet содержит 10 простых полей и одну группу строк. Нужны id и v, фильтров и сохранённого индекса нет. Сколько блоков данных столбцов требуется в модели с отдельным блоком на поле? Метаданные не считай.
explanation: Нужно по одному блоку для id и v. Доля байтов зависит от размеров.
expected: '2'
pool: practice
family: d2-s1-parquet-predict
revision: 2
~~~

##### Столбцы фильтра

Чтобы отобрать строки по status, его иногда надо прочитать даже при выводе только id. Множество устраняет повторное включение поля.

```python
needed = set(["id"])
needed.update(["status","id"])
```

| Вход или состояние до шага | После шага |
|---|---|
| Одно поле результата | Два разных поля для чтения |

~~~ml
kind: task
id: d2-s1-parquet-filter
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: В группе Parquet поля id, city, status. Требуется вывести только city для строк paid. По метаданным отбор невозможен. Сколько разных полей данных надо прочитать, если фильтр проверяет только status?
explanation: Нужны значения city и status. Поле id не участвует.
expected: '2'
pool: practice
family: d2-s1-parquet-filter
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-project-fields
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `projection(schema,wanted)` моделирует чтение Parquet. schema — список разных имён полей в физическом порядке, wanted — список имён из schema с возможными повторами. Верни необходимые имена один раз каждое в порядке schema.

  ```python
  def projection(schema, wanted):
      return list(wanted)
  ```
explanation: Обход схемы сохраняет физический порядок и исключает повтор.
solution: |-
  def projection(schema, wanted):
      return [c for c in schema if c in wanted]
starter: |-
  def projection(schema, wanted):
      return list(wanted)
check:
  kind: calls
  function: projection
  cases:
  - calls:
    - args:
      - - id
        - v
        - t
      - - t
        - id
        - t
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - id
      - t
  - calls:
    - args:
      - - v
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
pool: practice
family: d2-s1-project-fields
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-block-bytes
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: 'Напишите с нуля функцию `read_bytes(groups, output, filters)`. groups — список словарей {имя поля: размер блока в байтах}, по одному на группу строк Parquet. Списки output и filters задают поля вывода и проверки, все имена есть в каждой группе. Читаются все группы, каждый нужный блок один раз, метаданные не учитывай. Верни общее число байтов.'
explanation: Одно поле может участвовать и в выводе, и в отборе. Суммируем размеры по объединению имён.
solution: |-
  def read_bytes(groups, output, filters):
      fields = set(output)
      fields.update(filters)
      return sum(g[k] for g in groups for k in fields)
starter: '# Напишите решение здесь'
check:
  kind: calls
  function: read_bytes
  cases:
  - calls:
    - args:
      - - x: 2
          y: 5
          z: 20
        - x: 3
          y: 1
          z: 5
      - - x
      - - y
        - x
      save: result
    assertions:
    - op: eq
      left: result
      value: 11
  - calls:
    - args:
      - []
      - - x
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: 0
  - calls:
    - args:
      - - k: 5
      - []
      - - k
      save: result
    assertions:
    - op: eq
      left: result
      value: 5
pool: practice
family: d2-s1-block-bytes
revision: 1
~~~

#### 2.9. Состояние между вызовами

Вернёмся к повторам из раздела 2.2.1. Даже верно написанное обновление может использовать остатки прошлой обработки. В Python значение аргумента по умолчанию создаётся при выполнении определения функции.

##### Общий изменяемый объект

Изменяемый объект можно изменить на месте. Если это значение по умолчанию, следующий вызов без аргумента видит те же изменения.

```python
def remember(x, seen=[]):
    seen.append(x)
    return seen
print(remember(2))
print(remember(5))
```

| Вход или состояние до шага | После шага |
|---|---|
| Вызовы с 2 и 5 | Сначала [2], затем [2, 5] |

~~~ml
kind: task
id: d2-s1-mutable-predict
skill: etl_elt_pandas
type: predict
difficulty: 1
prompt: |
  Дана функция:

  ```python
  def add_total(amount, totals={}):
      totals["sum"] = totals.get("sum", 0) + amount
      return totals
  ```

  Сначала вызывают `add_total(100)`.
  Потом сразу ещё раз вызывают `add_total(100)`, снова без второго аргумента.

  Чему равно значение `sum` в словаре, который вернул второй вызов? Введи одно число.
expected: '200'
explanation: |
  Словарь по умолчанию один и тот же для обоих вызовов. Первый вызов записал `100`, второй добавил ещё `100`.
pool: practice
family: d2-s1-mutable-predict
revision: 2
~~~

##### Свежий накопитель

Локальный словарь создаётся заново при каждом входе. Это изолирует расчёты. Идемпотентность записи результата во внешнюю таблицу по-прежнему зависит от способа записи.

```python
def count_keys(keys):
    counts = {}
    for k in keys:
        counts[k] = counts.get(k,0) + 1
    return counts
```

| Вход или состояние до шага | После шага |
|---|---|
| Два вызова с [7] | Два разных словаря {7: 1} |

~~~ml
kind: task
id: d2-s1-mutable-mean
skill: etl_elt_pandas
type: single
difficulty: 1
prompt: Функция по ошибке сохраняет сумму и счётчик между вызовами. Два раза передали [2,4] и оба раза получили среднее 3. Какой следующий вход обнаружит ошибку по значению среднего?
explanation: При добавлении 9 накопленное среднее станет 21/5 вместо 9. У первых двух наборов среднее опять равно 3.
options:
- id: '0'
  text: '[3]'
- id: '1'
  text: '[1,5]'
- id: '2'
  text: '[9]'
correct:
- '2'
pool: practice
family: d2-s1-mutable-mean
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-fresh
skill: etl_elt_pandas
type: code
difficulty: 1
prompt: |-
  В стартовом файле допущена ошибка — найдите и исправьте её.

  `totals(values)` возвращает новый словарь с единственным ключом sum и суммой списка целых чисел. Каждый вызов независим.

  ```python
  def totals(values, state={}):
      state["sum"] = state.get("sum",0) + sum(values)
      return state
  ```
explanation: У общей переменной по умолчанию сохраняется и значение, и идентичность словаря.
solution: |-
  def totals(values):
      return {"sum":sum(values)}
starter: |-
  def totals(values, state={}):
      state["sum"] = state.get("sum",0) + sum(values)
      return state
check:
  kind: calls
  function: totals
  cases:
  - calls:
    - args:
      - - 1
        - 2
      save: result
    assertions:
    - op: eq
      left: result
      value:
        sum: 3
  - calls:
    - args:
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value:
        sum: 0
  - calls:
    - args:
      - - 5
      save: a
    - args:
      - []
      save: b
    assertions:
    - op: eq
      left: a
      value:
        sum: 5
    - op: eq
      left: b
      value:
        sum: 0
    - op: is_not
      left: a
      right: b
pool: practice
family: d2-s1-fresh
revision: 1
~~~

~~~ml
kind: task
id: d2-s1-aggregate-csv
skill: etl_elt_pandas
type: code
pool: practice
difficulty: 3
prompt: |-
  Напиши с нуля функцию `aggregate_large_csv(chunk_texts, group_col, value_col, usecols)`, которая имитирует потоковую агрегацию большого CSV-файла.

  Вход:
  - `chunk_texts` — список строк, каждый элемент — CSV-чанк с заголовком;
  - `group_col` — имя столбца группировки;
  - `value_col` — имя числового столбца;
  - `usecols` — список столбцов, которые разрешено читать.

  Требования:
  1. Каждый чанк нужно читать через `pd.read_csv(io.StringIO(text), usecols=usecols)`.
  2. После обработки чанк нельзя сохранять в общий список.
  3. По каждой группе нужно накопить `sum` и `count` по всем чанкам.
  4. Среднее нужно посчитать только в конце как `sum / count`.
  5. Функция должна вернуть словарь `{группа: среднее}`, округлённый до 2 знаков.
  6. Повторный вызов с теми же аргументами должен давать тот же результат.

  Пример для `group_col = "grp"`, `value_col = "val"`, `usecols = ["grp", "val"]`:
  - чанк 1: группа `A`, значение `100` (плюс лишний столбец `noise`)
  - чанк 2: группа `A`, значения `5` и `5` (плюс лишний столбец `noise`)
  - результат: `{"A": 36.67}`

  Ключи — одиночные латинские буквы без пропусков. Столбцы различны. Числа могут быть нулевыми, отрицательными или пропущенными (пустое поле). Игнорируй пропуски, исключи группы без чисел, при отсутствии групп верни {}. Округление — Python round(x, 2). Чанк может содержать один заголовок. usecols всегда содержит оба требуемых поля.
explanation: |-
  Правильное решение делает три вещи одновременно:
  - читает только нужные колонки через `usecols`;
  - не хранит все чанки в памяти;
  - считает среднее через накопление `sum` и `count`, а не через средние по чанкам.

  Отдельная ловушка — состояние между вызовами. Если накопители создать в аргументах по умолчанию, результат одного вызова потечёт в следующий.

  При нулевом count среднего нет. Исключаем такой ключ только после обработки последнего чанка.
hints:
- Что достаточно помнить о каждой группе?
starter: |
  # Напишите решение здесь


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-s1-aggregate-csv/
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      chunks = [
          (data_dir / "chunk_1.csv").read_text(encoding="utf-8"),
          (data_dir / "chunk_2.csv").read_text(encoding="utf-8"),
      ]
      print("chunks:", len(chunks), "usecols:", ["grp", "val"])
      # Раскомментируйте после реализации функции:
      # print("result:", aggregate_large_csv(chunks, "grp", "val", ["grp", "val"]))
solution: |
  def aggregate_large_csv(chunk_texts, group_col, value_col, usecols):
      import io
      import pandas as pd

      sums = {}
      counts = {}

      for text in chunk_texts:
          df = pd.read_csv(io.StringIO(text), usecols=usecols)
          stats = df.groupby(group_col)[value_col].agg(["sum", "count"])

          for key, row in stats.iterrows():
              sums[key] = sums.get(key, 0.0) + float(row["sum"])
              counts[key] = counts.get(key, 0) + int(row["count"])

      return {k: round(sums[k] / counts[k], 2) for k in sums if counts[k]}
check:
  kind: calls
  function: aggregate_large_csv
  cases:
  - calls:
    - args:
      - - |
          grp,val,noise
          A,100,x
        - |
          grp,val,noise
          A,5,y
          A,5,z
      - grp
      - val
      - - grp
        - val
      save: res1
    - args:
      - - |
          grp,val,noise
          A,100,x
        - |
          grp,val,noise
          A,5,y
          A,5,z
      - grp
      - val
      - - grp
        - val
      save: res2
    assertions:
    - op: eq
      left: res1
      value:
        A: 36.67
    - op: eq
      left: res2
      value:
        A: 36.67
  - calls:
    - args:
      - - |
          grp,val
          B,5
          B,10
        - |
          grp,val
          B,1
      - grp
      - val
      - - grp
        - val
      save: res
    assertions:
    - op: eq
      left: res
      value:
        B: 5.33
  - calls:
    - args:
      - - |
          key,x
          A,2
      - key
      - x
      - - key
        - x
      save: first
    - args:
      - - |
          key,x
          A,6
      - key
      - x
      - - key
        - x
      save: second
    assertions:
    - op: eq
      left: first
      value:
        A: 2
    - op: eq
      left: second
      value:
        A: 6
  - calls:
    - args:
      - - |
          key,x
          X,
          B,0
          A,
        - |
          key,x
          B,-3
          A,8
          X,
      - key
      - x
      - - key
        - x
      save: result
    assertions:
    - op: eq
      left: result
      value:
        B: -1.5
        A: 8.0
  - calls:
    - args:
      - []
      - key
      - x
      - - key
        - x
      save: result
    assertions:
    - op: eq
      left: result
      value: {}
  - calls:
    - args:
      - - |
          key,x
      - key
      - x
      - - key
        - x
      save: result
    assertions:
    - op: eq
      left: result
      value: {}
  - calls:
    - args:
      - - |
          key,x
          X,
      - key
      - x
      - - key
        - x
      save: result
    assertions:
    - op: eq
      left: result
      value: {}
family: d2-s1-aggregate-csv
revision: 2
~~~

#### Источники и прототипы задач

[Microsoft — ETL и ELT](https://learn.microsoft.com/en-us/azure/architecture/data-guide/relational-data/etl) · [SQLite — UPSERT](https://www.sqlite.org/lang_upsert.html) · [Транзакции](https://www.sqlite.org/lang_transaction.html) · [Рекомендации Airflow по повторному выполнению](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)

[pandas — большие таблицы](https://pandas.pydata.org/docs/user_guide/scale.html) · [read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html) · [merge](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html) · [Формат Parquet](https://parquet.apache.org/docs/file-format/) · [Python — значения по умолчанию](https://docs.python.org/3.12/tutorial/controlflow.html#default-argument-values)

Темы собеседований — [Data Science Interviews](https://github.com/alexeygrigorev/data-science-interviews) и [Interview Query — Data Engineering](https://www.interviewquery.com/p/data-engineer-interview-questions). Задачи на повторную загрузку и память составлены для учебных данных курса.

## Закрепление

### Итоговый тест

~~~ml
kind: task
id: d2-final-sql-single
family: d2-final-sql-single
pool: practice
skill: sql_analytics
type: single
difficulty: 2
prompt: |
  Даны таблицы `clients` и `orders`.

  `clients`:

  | client_id | name |
  |---:|---|
  | 1 | Ирина |
  | 2 | Лев |
  | 3 | Григорий |
  | 4 | Вера |

  `orders`:

  | order_id | client_id | amount_kopecks | status |
  |---:|---:|---:|---|
  | 10 | 1 | 100 | paid |
  | 11 | 1 | 200 | paid |
  | 12 | 2 | 50 | new |
  | 13 | 3 | 70 | canceled |
  | 14 | 3 | 80 | paid |

  У клиента 4 заказов нет. Выполняется запрос:

  ```sql
  SELECT c.client_id,
         COUNT(o.order_id) AS n_paid,
         COALESCE(SUM(o.amount_kopecks), 0) AS paid_total
  FROM clients AS c
  LEFT JOIN orders AS o
    ON c.client_id = o.client_id
   AND o.status = 'paid'
  GROUP BY c.client_id
  HAVING COUNT(o.order_id) >= 1
  ORDER BY c.client_id;
  ```

  Какие строки вернёт этот запрос?
options:
- id: '0'
  text: 'Две строки: (1, 2, 300) и (3, 1, 80).'
- id: '1'
  text: 'Четыре строки: (1, 2, 300), (2, 0, 0), (3, 1, 80), (4, 0, 0).'
- id: '2'
  text: 'Четыре строки: (1, 2, 300), (2, 1, 0), (3, 1, 80), (4, 1, 0).'
- id: '3'
  text: 'Одну строку: (1, 2, 300).'
correct:
- '0'
explanation: 'Фильтр `o.status = ''paid''` стоит в `ON`, поэтому `LEFT JOIN` сохраняет всех клиентов, но `COUNT(o.order_id)` считает только оплаченные заказы. У клиентов 2 и 4 оплаченных заказов нет: `n_paid = 0`, и `HAVING COUNT(o.order_id) >= 1` их отбрасывает. Остаются клиент 1 с двумя оплатами на 300 и клиент 3 с одной оплатой на 80. Строки вида (2, 1, 0) и (4, 1, 0) получаются только при `COUNT(*)`, который считает и NULL-строку, добавленную `LEFT JOIN`.'
revision: 2
~~~

~~~ml
kind: task
id: d2-final-etl-single
family: d2-final-etl-single
pool: practice
skill: etl_elt_pandas
type: single
difficulty: 2
prompt: |
  Большой CSV читается чанками. Для группировки `grp` и числового столбца `val` нужно получить среднее по всей группе, не накапливая все чанки в памяти.

  Чанки имеют такой вид:

  | chunk | grp | val |
  |---:|---|---:|
  | 1 | A | 100 |
  | 2 | A | 5 |
  | 2 | A | 5 |

  Чему равно истинное среднее по группе `A`, округлённое до двух знаков?
options:
- id: '0'
  text: '52.50'
- id: '1'
  text: '55.00'
- id: '2'
  text: '36.67'
- id: '3'
  text: '100.00'
correct:
- '2'
explanation: 'Нельзя усреднять средние по чанкам: в первом чанке одна строка, во втором — две. Правильно накопить `sum = 100 + 5 + 5 = 110` и `count = 1 + 2 = 3`, затем разделить: `110 / 3 ≈ 36.67`.'
revision: 2
~~~

### Итоговая задача

~~~ml
kind: task
id: d2-final-upsert-code
family: d2-final-upsert-code
pool: practice
skill: etl_elt_pandas
type: code
difficulty: 2
prompt: |
  Напиши с нуля функцию `upsert_rows(existing, incoming)`, которая имитирует идемпотентное обновление словаря по ключу.

  Вход:
  - `existing` — словарь `{order_id: amount_kopecks}`, где `order_id` — строка, например `"1"`; словарь может быть пустым;
  - `incoming` — список пар `[order_id, amount_kopecks]`, где `order_id` — строка; один и тот же `order_id` может встречаться несколько раз, актуальным считается последнее значение.

  Функция должна вернуть новый словарь, не изменяя исходный `existing`. В результат должны войти все записи из `existing`; для совпадающих ключей значение заменяется последним значением из `incoming`. Новые ключи из `incoming` добавляются.
starter: |
  # Напишите решение здесь


  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-final-upsert-code/
      import json
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      existing = json.loads((data_dir / "existing.json").read_text(encoding="utf-8"))
      incoming = json.loads((data_dir / "batch.json").read_text(encoding="utf-8"))
      print("existing:", existing)
      print("incoming:", incoming)
      # Раскомментируйте после реализации функции:
      # print(upsert_rows(existing, incoming))
solution: |
  def upsert_rows(existing, incoming):
      result = dict(existing)
      for key, value in incoming:
          result[key] = value
      return result
check:
  kind: calls
  function: upsert_rows
  cases:
  - bindings:
      ex:
        '1': 55000
        '2': 100000
    calls:
    - args:
      - ref: ex
      - - - '2'
          - 120000
        - - '3'
          - 90000
        - - '3'
          - 95000
      save: res
    assertions:
    - op: eq
      left: res
      value:
        '1': 55000
        '2': 120000
        '3': 95000
    - op: eq
      left: ex
      value:
        '1': 55000
        '2': 100000
  - bindings:
      ex: {}
    calls:
    - args:
      - ref: ex
      - - - '4'
          - 19999
        - - '4'
          - 20000
      save: res
    assertions:
    - op: eq
      left: res
      value:
        '4': 20000
    - op: eq
      left: ex
      value: {}
  - bindings:
      ex:
        '10': 18000
    calls:
    - args:
      - ref: ex
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value:
        '10': 18000
    - op: eq
      left: ex
      value:
        '10': 18000
    - op: is_not
      left: res
      right: ex
  - bindings:
      ex:
        '1': 1
    calls:
    - args:
      - ref: ex
      - - - '1'
          - 2
        - - '1'
          - 3
      save: res
    assertions:
    - op: eq
      left: res
      value:
        '1': 3
    - op: eq
      left: ex
      value:
        '1': 1
explanation: Копия `dict(existing)` защищает исходный словарь от изменения. Последовательный проход по `incoming` перезаписывает ключ последним значением, поэтому повторный вызов с теми же данными даёт тот же результат.
revision: 2
~~~

## Банк контроля

~~~ml
kind: task
id: d2-ctrl-left-coalesce-predict
skill: sql_analytics
type: predict
difficulty: 2
pool: control
prompt: |
  Предскажи результат запроса. Схема таблиц: `clients(client_id, name, city, tier)` и `orders(order_id, client_id, created_at, amount_kopecks, status)`. В таблице `clients` 6 клиентов: `1` (Ирина), `2` (Лев, `tier = NULL`), `3` (Григорий, `tier = NULL`), `4` (Вера), `5` (Сергей), `6` (Валерия).

  В таблице `orders` 11 заказов (`7` `'paid'`, `2` `'new'`, `2` `'canceled'`):
  - у клиента `1` — 3 оплаченных заказа (`55000`, `100000`, `100000`);
  - у клиента `2` — 0 оплаченных (`new` `19999`, `canceled` `20000`);
  - у клиента `3` — 2 оплаченных (`90000`, `150050`);
  - у клиента `4` — 1 оплаченный (`30000`) и 1 `'new'` (`30000`);
  - у клиента `5` — заказов нет;
  - у клиента `6` — 1 оплаченный (`18000`) и 1 `'canceled'` (`8500`).

  Какое число выведет запрос?

  ```sql
  SELECT COALESCE(SUM(o.amount_kopecks), 0) AS paid_sum
  FROM clients AS c
  LEFT JOIN orders AS o
    ON o.client_id = c.client_id AND o.status = 'paid'
  WHERE c.client_id = 5;
  ```
expected: '0'
explanation: У клиента 5 (Сергей) нет заказов в orders, поэтому LEFT JOIN сохраняет его строку с NULL в столбцах правой таблицы. SUM() по NULL возвращает NULL, а COALESCE(..., 0) заменяет его на 0.
family: d2-ctrl-left-coalesce-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-ctrl-parquet-single
skill: etl_elt_pandas
type: single
difficulty: 1
pool: control
prompt: В витрине 200 столбцов, 50 миллионов строк. Нужны только 15 полей без фильтров. Какое свойство Parquet может сократить объём чтения по сравнению с обычным CSV?
options:
- id: '0'
  text: Раздельные блоки столбцов
- id: '1'
  text: Сортировка по первому полю по умолчанию
- id: '2'
  text: Равные размеры всех полей
correct:
- '0'
explanation: Можно пропускать блоки остальных 185 полей. Экономия не обязана равняться 185/200 объёма файла.
family: d2-ctrl-parquet-single
revision: 2
~~~

~~~ml
kind: task
id: d2-ctrl-sql-predict
skill: sql_analytics
type: predict
difficulty: 1
pool: control
prompt: |
  Что выведет `SQLite`-запрос:

  ```sql
  SELECT grp, COUNT(*)
  FROM t
  GROUP BY grp
  HAVING COUNT(*) > 1;
  ```

  таблицы `t(id, grp, val)` со строками `(1, A, 10)`, `(2, A, 10)`, `(3, B, 5)`? Формат ответа: `grp|count`.
expected: A|2
explanation: После GROUP BY только группа A имеет COUNT(*) = 2, поэтому выводится A|2.
family: d2-ctrl-sql-predict
revision: 2
~~~

~~~ml
kind: task
id: d2-ctrl-etl-code
explanation: UPSERT обновляет существующие записи по ключу id и вставляет новые из batch, поэтому повторное применение того же батча идемпотентно и не создаёт дублей.
skill: etl_elt_pandas
type: code
pool: control
prompt: Напишите с нуля функцию `upsert_rows(existing, batch)`. Входы — списки словарей с целым id и строкой value. В existing ключи уникальны. Добавьте новые ключи из batch и замените значения совпавших, при повторе берите последнюю запись. Верните список пар [id, value] в виде вложенных списков по возрастанию id. Каждый вход может быть пустым.
difficulty: 2
starter: |
  # Напишите решение здесь

  if __name__ == "__main__":
      # Данные: courses/ML-Engineer/data/d2-ctrl-etl-code/
      import json
      from pathlib import Path
      data_dir = Path(__file__).resolve().parent
      existing = json.loads((data_dir / "existing.json").read_text(encoding="utf-8"))
      batch = json.loads((data_dir / "batch.json").read_text(encoding="utf-8"))
      print(existing, batch)
      # print(upsert_rows(existing, batch))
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
      - - id: 1
          value: a
      - - id: 1
          value: b
        - id: 2
          value: c
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - b
      - - 2
        - c
  - calls:
    - args:
      - - id: 2
          value: x
        - id: 1
          value: y
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - y
      - - 2
        - x
  - calls:
    - args:
      - []
      - - id: 3
          value: a
        - id: 3
          value: b
      save: result
    assertions:
    - op: eq
      left: result
      value:
      - - 3
        - b
  - calls:
    - args:
      - []
      - []
      save: result
    assertions:
    - op: eq
      left: result
      value: []
family: d2-ctrl-etl-code
revision: 2
~~~

~~~ml
kind: task
id: d2-ctrl-etl-written
explanation: Единая транзакция защищает замену дня от частичной записи. За устойчивость к повтору отвечает сама полная замена.
skill: etl_elt_pandas
type: written
pool: control
prompt: В дневной таблице строки за 1 мая. Загрузка A добавляет тот же непустой пакет в одной транзакции без уникальных ключей. Загрузка B удаляет 1 мая, подтверждает удаление и отдельно записывает тот же полный снимок дня. Объясните идемпотентность и атомарность, разберите повтор и сбой для A и B. Как изменить B с помощью BEGIN, COMMIT и ROLLBACK?
rubric:
- id: idempotency
  points: 35
  full: Повтор A создаёт дубли, повтор B воспроизводит тот же снимок. Объяснена идемпотентность.
  half: Дано общее определение без примера.
- id: atomicity
  points: 35
  full: Для B указаны BEGIN до удаления, COMMIT после всех вставок и ROLLBACK при сбое. Объяснена атомарность.
  half: Упомянута транзакция без объяснения отката.
- id: difference
  points: 30
  full: Показана независимость свойств на A и B, включая сбой после подтверждения удаления.
  half: Различие указано частично.
difficulty: 2
reference: Повтор A создаёт копии, но при откате транзакции частичного добавления нет. B идемпотентна при успешном повторе, однако после подтверждённого удаления сбой оставит пустой день. Открыть BEGIN до удаления, вставить снимок и выполнить COMMIT только после всех вставок. При ошибке выполнить ROLLBACK.
family: d2-ctrl-etl-written
revision: 2
~~~
