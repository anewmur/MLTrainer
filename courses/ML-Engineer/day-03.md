---
id: sql-adv-03
order: 3
title: Продвинутый SQL, оконные функции и Point-in-Time джойны
skills: [sql_analytics, point_in_time_features]
livecoding_default: 5
planned_minutes: 480
---
# Занятие 3. Продвинутый SQL и признаки на момент прогноза

Один клиент оформил два заказа, а отчёт насчитал шесть. Другой получил прогноз по анализу, который лаборатория опубликовала на следующие сутки. Обе ошибки можно найти до обучения модели. Для этого у каждой строки надо установить ключ и границу доступной истории.

| Этап | Минуты |
|---|---:|
| Livecoding и повторение | 30 + 10 |
| Соединения, ранги, рамки, индексы | 45 + 45 + 60 + 55 |
| История, pandas, метки | 75 + 60 + 55 |
| Закрепление | 45 |

Время включает чтение, решение и проверку. Отложенный контроль проходит отдельно. Для практики нужны SQLite с поддержкой окон и EXCLUDE, Python 3.12, pandas 2.2.3 и NumPy 2.2.6. Данные в примерах небольшие. Время в одной задаче всегда дано в одной временной зоне.

## Livecoding

**Два указателя · 30 минут.** Приём «два указателя» (Two Pointers) используют на отсортированных массивах и потоках событий: вместо вложенного перебора всех пар ($O(n^2)$ или $O(n \cdot m)$) по данным идут два индекса (указателя), каждый из которых сдвигается только в одну сторону. За счёт этого каждый список проходится один раз, за линейное время.

Напиши пять функций с указанными входами и возвращаемыми значениями. Начни с двух классических задач на одном отсортированном массиве, чтобы отработать движение индексов с краёв к центру. Остальные три позиции переносят тот же приём на работу с временными рядами: слияние журналов, поиск последнего события до прогноза и подсчёт событий в скользящем окне.

| № | Задача | Вход | Результат для самопроверки |
| --- | --- | --- | --- |
| 1 | Квадраты по порядку. Массив уже отсортирован по возрастанию, но содержит отрицательные числа, поэтому самый большой квадрат лежит либо слева, либо справа. Сравнивай модули на краях и заполняй ответ справа | `[-4,-1,2]` | `[1,4,16]` |
| 2 | Самый вместительный резервуар. Даны высоты вертикальных стенок на расстоянии 1 друг от друга. Выбери две стенки так, чтобы площадь (расстояние между ними, умноженное на меньшую высоту) была максимальной | `[1,8,6,2,5,4,8,3,7]` | `49` |
| 3 | Слей два отсортированных по времени потока событий в один общий список, сохрани повторы | `[1,4,4]` и `[2,4]` | `[1,2,4,4,4]` |
| 4 | Для каждого прогноза найди последний день события строго раньше него (`< t`). Если таких событий ещё не было, верни `None`. Оба списка отсортированы | события `[2,5,8]`, прогнозы `[2,6,8,9]` | `[None,5,5,8]` |
| 5 | Для каждого правого края `t` посчитай, сколько событий попало в полуинтервал `[t−3, t)` — то есть с датой `>= t−3` и `< t`. Оба списка отсортированы | события `[1,2,2,5]`, края `[2,4,5,6]` | `[1,3,2,1]` |

**Разбор пятой задачи.** Проведи две черты (два указателя `l` и `r`) в отсортированном списке событий `[1, 2, 2, 5]`:

* левый указатель `l` стоит перед первым событием с датой не меньше `t−3`;
* правый указатель `r` стоит перед первым событием с датой не меньше `t`.

Расстояние `r − l` между чертами и есть число событий внутри `[t−3, t)`. Проследим по шагам:

* `t = 2`, окно `[−1, 2)`: `l = 0` (перед `1`), `r = 1` (перед первой `2`). Ответ `1 − 0 = 1` (событие `1`).
* `t = 4`, окно `[1, 4)`: `l = 0` (перед `1`), `r = 3` (перед `5`). Ответ `3 − 0 = 3` (события `1, 2, 2`).
* `t = 5`, окно `[2, 5)`: `l = 1` (перед первой `2`), `r = 3` (перед `5`). Ответ `3 − 1 = 2` (обе двойки остаются внутри, пятёрка ещё снаружи).
* `t = 6`, окно `[3, 6)`: `l = 3` (перед `5`), `r = 4` (за концом списка). Ответ `4 − 3 = 1` (событие `5`).

Если правые края `t` идут по возрастанию, оба указателя только двигаются вперёд и каждый проходит список событий не более одного раза.

Для самопроверки объясни, почему при равных датах на правой границе нельзя сдвигать указатель за всю группу. Что произойдёт с линейным проходом, если следующий прогноз окажется раньше предыдущего?

В первом случае в историю попадут события самого прогноза. Во втором придётся вернуть указатели назад или заранее отсортировать прогнозы, сохранив исходные позиции.

## Повторение и контроль

Задания для повторения и контроля появятся автоматически.

## Основной блок

### Тема 1. Как сохранить смысл строки в SQL

Вспомни SQL из занятия 2. `SELECT` выбирает поля, `FROM` задаёт источник, `AS` даёт короткое имя. `WHERE` отбирает строки, `GROUP BY` сворачивает их в группы, `HAVING` фильтрует готовые группы. `ORDER BY` сортирует выдачу по возрастанию, `DESC` меняет направление.

`NULL` обозначает неизвестное значение. `IS NOT NULL` проверяет его отсутствие. `COUNT(*)` считает строки, `COUNT(x)` — известные x. Агрегаты сводят набор к одному значению. `SUM` складывает, `AVG` усредняет, `MAX` берёт максимум. При отсутствии известных значений все три дают `NULL`. `ROUND(x, 2)` округляет до двух знаков.

#### 1.1. Гранулярность и соединения

#### 1.1.1. Одна строка на клиента

##### Ключ результата

Гранулярность задаёт, чему соответствует строка. Ключ — набор полей, однозначно определяющий её. Если отчёт строится по клиентам, проверь, сколько раз каждый ключ встречается до суммирования.

```sql
SELECT client_id, COUNT(*) AS n FROM orders GROUP BY client_id;
```

| Вход | Результат |
|---|---|
| Клиенты заказов 7, 7, 9 | Пары (7, 2), (9, 1) |

##### Два независимых соединения

`JOIN` сопоставляет строки по условию `ON`. `LEFT JOIN` дополнительно сохраняет строку слева при отсутствии пары, заполняя правые поля пропусками. При двух независимых связях каждый заказ соединяется с каждым устройством того же клиента.

```sql
SELECT c.client_id, o.order_id, d.device_id
FROM clients c
LEFT JOIN orders o ON o.client_id=c.client_id
LEFT JOIN devices d ON d.owner_id=c.client_id;
```

~~~ml
kind: image
id: d3-fig-1
src: assets/day-03/join.svg
alt: Один клиент · два заказа · три устройства. Каждому заказу соответствуют три строки. После группировки по клиенту их вклад в сумму сохраняется.
caption: Каждому заказу соответствуют три строки. После группировки по клиенту их вклад в сумму сохраняется.
~~~

##### Повторы сумм

`DISTINCT` внутри агрегата оставляет разные значения аргумента. Два одинаковых чека могут принадлежать разным заказам.

```sql
SELECT SUM(DISTINCT amount_kopecks) FROM orders;
```

| Вход | Результат |
|---|---|
| Чеки 4, 4, 6 | 10 при выручке 14 |

##### Промежуточный итог

`WITH` даёт имя результату подзапроса на время одного оператора. Такой результат называют CTE. Несколько CTE перечисляют через запятую. Если заранее свернуть каждую историю по владельцу, при соединении не возникнут лишние пары.

```sql
WITH d AS (SELECT owner_id, COUNT(*) AS n FROM devices GROUP BY owner_id)
SELECT c.client_id, d.n FROM clients c LEFT JOIN d ON d.owner_id=c.client_id;
```

| Вход | Результат |
|---|---|
| У 7 два устройства, у 9 нет | (7, 2), (9, NULL) |

##### Пустой итог

`COALESCE` возвращает первый известный аргумент. Для счётчика отсутствующей группы естественен ноль. Для неизвестной цены такая замена меняет смысл.

```sql
SELECT COALESCE(NULL, 0);
```

| Вход | Результат |
|---|---|
| Нет группы | 0 |

##### Сумма по условию

`CASE` проверяет ветви `WHEN` сверху вниз и берёт результат `THEN` первой истинной ветви. `ELSE` задаёт остаток, `END` завершает выражение.

```sql
SELECT SUM(CASE WHEN status='paid' THEN amount_kopecks ELSE 0 END) FROM orders;
```

| Вход | Результат |
|---|---|
| paid 40, new 60 | 40 |

~~~ml
kind: task
id: d3-t1-join-predict
revision: 2
skill: sql_analytics
type: predict
difficulty: 2
prompt: 'Предскажи результат. Выполняются два `LEFT JOIN` подряд от таблицы `clients`: сначала `LEFT JOIN orders` по `orders.client_id = clients.client_id`, затем `LEFT JOIN devices` по `devices.owner_id = clients.client_id`. В `clients` ровно одна строка на клиента. У клиента `1` в `orders` ровно 3 строки, а в `devices` — 2 строки. Сколько строк получится для клиента `1` после обоих `LEFT JOIN` до `GROUP BY`? Введи одно целое число.'
expected: '6'
explanation: 'Каждому из 3 заказов клиента 1 соответствуют оба его устройства: 3 × 2 = 6 строк.'
pool: practice
family: d3-t1-join-predict
~~~

~~~ml
kind: task
id: d3-equal-orders
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  У клиента заказы на 80, 80 и 50 копеек и два устройства. После соединения заказов с устройствами по клиенту аналитик считает `SUM(DISTINCT amount)`. Какую сумму он получит и как она соотносится с выручкой?

  Выбери один вариант.
explanation: DISTINCT удаляет повторы суммы, включая второй реальный заказ на 80. Правильная выручка равна 210.
options:
- id: '0'
  text: 210, совпадает
- id: '1'
  text: 130, занижена
- id: '2'
  text: 420, завышена
correct:
- '1'
pool: practice
family: d3-equal-orders
revision: 1
~~~

~~~ml
kind: task
id: d3-order-total
skill: sql_analytics
type: project
difficulty: 2
prompt: |-
  В стартовом файле допущена ошибка. Найди и исправь её.

  В `clients(client_id, name)` клиент уникален. В `orders(order_id, client_id, amount_kopecks, status)` у него может быть сколько угодно заказов. Верни по каждому клиенту `client_id, n, total` — число заказов всех статусов и сумму в копейках. Обе величины равны нулю при отсутствии заказов. Сортировка по возрастанию `client_id`.
explanation: |-
  Для клиента без заказов остаётся строка с пустой правой частью. Считай непустые ключи заказа.

  ```sql
  SELECT c.client_id, COUNT(o.order_id) AS n, COALESCE(SUM(o.amount_kopecks),0) AS total
  FROM clients c LEFT JOIN orders o ON o.client_id=c.client_id
  GROUP BY c.client_id ORDER BY c.client_id;
  ```
pool: practice
family: d3-order-total
revision: 1
project_path: projects/day-03/d3-order-total/project.yaml
~~~

~~~ml
kind: task
id: d3-t1-join-agg-sql
family: d3-t1-join-agg-sql
revision: 1
skill: sql_analytics
type: project
pool: practice
difficulty: 1
prompt: |-
  В стартовом файле `query.sql` допущена ошибка — найди и исправь её.

  Даны три таблицы: `clients(client_id, name)`, `orders(order_id, client_id, amount_kopecks, status)` и `devices(device_id, owner_id)`. У клиента может быть несколько заказов (в том числе с одинаковой суммой) и несколько устройств; у части клиентов нет заказов или устройств; в `devices.owner_id` встречаются `NULL` и несуществующие `client_id`.

  Нужно для каждого клиента из `clients` посчитать:
  - `n_orders` — общее число заказов клиента (все статусы);
  - `paid_sum` — сумму `amount_kopecks` по заказам со статусом `'paid'` (если оплаченных заказов нет — `0`);
  - `n_devices` — число устройств, принадлежащих клиенту (`0`, если устройств нет).

  Выведи столбцы `client_id`, `n_orders`, `paid_sum`, `n_devices` и отсортируй по `client_id` по возрастанию.
explanation: |-
  В стартовом запросе два `LEFT JOIN` подряд размножают строки: каждый заказ клиента умножается на каждое его устройство. Исправление — предварительно свернуть `orders` и `devices` до одной строки на `client_id` в отдельных CTE, и только затем соединить их с `clients`.

  ```sql
  WITH o AS (
    SELECT client_id,
           COUNT(*) AS n_orders,
           SUM(CASE WHEN status = 'paid' THEN amount_kopecks ELSE 0 END) AS paid_sum
    FROM orders
    GROUP BY client_id
  ),
  d AS (
    SELECT owner_id AS client_id, COUNT(*) AS n_devices
    FROM devices
    WHERE owner_id IS NOT NULL
    GROUP BY owner_id
  )
  SELECT c.client_id,
         COALESCE(o.n_orders, 0) AS n_orders,
         COALESCE(o.paid_sum, 0) AS paid_sum,
         COALESCE(d.n_devices, 0) AS n_devices
  FROM clients AS c
  LEFT JOIN o ON o.client_id = c.client_id
  LEFT JOIN d ON d.client_id = c.client_id
  ORDER BY c.client_id;
  ```
project_path: projects/day-03/d3-t1-join-agg-sql/project.yaml
~~~

#### 1.1.2. Сохранить клиента без совпадений

##### Где применять фильтр

Условие в `ON` определяет допустимые пары. Условие в `WHERE` проверяет уже полученные строки. У клиента только с отменой фильтр в WHERE удалит последнюю строку.

```sql
SELECT c.client_id, o.order_id FROM clients c
LEFT JOIN orders o ON c.client_id=o.client_id AND o.status='paid';
```

| Вход | Результат |
|---|---|
| Клиент 3, один отказ | (3, NULL) |

##### Неизвестный владелец

`NOT IN` требует, чтобы значение отличалось от каждого элемента набора. Сравнение с NULL даёт неопределённость. WHERE сохраняет только истину.

```sql
SELECT 8 NOT IN (2, NULL);
```

| Вход | Результат |
|---|---|
| Ищем 2 | Ложь |
| Ищем 8 | NULL |

##### Отсутствие подходящей строки

`NOT EXISTS` истинно, когда подзапрос пуст. Ссылка на внешнее поле связывает подзапрос с конкретным клиентом. Выбранная внутри единица лишь обозначает найденную строку.

```sql
SELECT c.client_id FROM clients c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.client_id=c.client_id);
```

| Вход | Результат |
|---|---|
| Клиенты 1, 2. Заказ у 1 | 2 |

~~~ml
kind: task
id: d3-t1-join-multi
revision: 2
skill: sql_analytics
type: multi
difficulty: 2
prompt: |-
  В таблице `clients` столбец `client_id` уникален и не содержит `NULL`. В таблице `orders` есть столбцы `order_id` (не `NULL`), `client_id` и `status`. В таблице `devices` столбец `owner_id` допускает `NULL`. Требуется сохранить всех клиентов, даже без оплаченных заказов. Отметь все верные утверждения.
   В первых трёх утверждениях рассматривай `clients c LEFT JOIN orders o ON o.client_id=c.client_id AND o.status='paid'` с группировкой по клиенту.
options:
- id: '0'
  text: Условие `o.status = 'paid'` в `ON` левого соединения сохраняет клиентов без оплаченных заказов.
- id: '1'
  text: Для клиента без оплат `COUNT(*)` равен нулю.
- id: '2'
  text: После `LEFT JOIN` с фильтром по статусу в `ON` выражение `COUNT(o.order_id)` даёт 0 для клиента без оплаченных заказов.
- id: '3'
  text: При наличии NULL среди owner_id фильтр `client_id NOT IN (SELECT owner_id FROM devices)` вернёт всех клиентов без устройств.
correct:
- '0'
- '2'
explanation: Условие в ON оставляет всех клиентов слева, а COUNT(o.order_id) считает только непустые совпадения (даёт 0, если совпадений нет). COUNT(*) даёт 1 даже для строки с NULL справа. Если подзапрос в NOT IN возвращает хотя бы один NULL, сравнение для несовпавших ключей даёт UNKNOWN и итоговая выдача пуста.
pool: practice
family: d3-t1-join-multi
~~~

~~~ml
kind: task
id: d3-t1-not-in-predict
revision: 1
skill: sql_analytics
type: predict
difficulty: 1
prompt: |-
  В таблице `clients` хранятся `client_id`: `1, 2, 3, 4`. В таблице `devices` хранятся `owner_id`: `1, 3, NULL`. Выполняется запрос:

  ```sql
  SELECT client_id
  FROM clients
  WHERE client_id NOT IN (SELECT owner_id FROM devices);
  ```

  Сколько строк вернёт этот запрос в SQLite? Введи одно целое число.
expected: '0'
explanation: Для 1 и 3 проверка NOT IN даёт FALSE. Для 2 и 4 сравнение с NULL даёт UNKNOWN, а TRUE AND UNKNOWN = UNKNOWN. WHERE оставляет только TRUE, поэтому возвращается 0 строк.
pool: practice
family: d3-t1-not-in-predict
~~~

~~~ml
kind: task
id: d3-without-device
skill: sql_analytics
type: project
difficulty: 2
prompt: |-
  В стартовом файле допущена ошибка. Найди и исправь её.

  Из `clients(client_id, name)` выбери клиентов без устройств в `devices(device_id, owner_id)`. Владелец может быть неизвестен (`NULL`) или отсутствовать в справочнике. Верни только `client_id` по возрастанию.
explanation: |-
  Проверка существования ищет конкретное совпадение. Строка без владельца ни с кем не совпадает.

  ```sql
  SELECT client_id FROM clients c WHERE NOT EXISTS (SELECT 1 FROM devices d WHERE d.owner_id=c.client_id) ORDER BY client_id;
  ```
pool: practice
family: d3-without-device
revision: 1
project_path: projects/day-03/d3-without-device/project.yaml
~~~

~~~ml
kind: task
id: d3-t1-no-paid-sql
family: d3-t1-no-paid-sql
revision: 1
skill: sql_analytics
type: project
pool: practice
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Даны таблицы `clients(client_id, name)`, `orders(order_id, client_id, amount_kopecks, status)` и `devices(device_id, owner_id)`.

  Найди всех клиентов из `clients`, у которых **нет ни одного оплаченного заказа** (`status = 'paid'`). В этот список должны попасть как клиенты только с неоплаченными заказами (`new`, `canceled`), так и клиенты вообще без заказов.

  Для каждого найденного клиента выведи столбцы:
  - `client_id`
  - `name`
  - `n_orders` — общее число всех его заказов (любого статуса, `0` если заказов нет);
  - `n_devices` — число его устройств (`0` если устройств нет).

  Отсортируй результат по `client_id` по возрастанию.
explanation: |-
  Отбор клиентов без оплаченных заказов надёжнее всего делать через `NOT EXISTS` (а не `NOT IN`), а счётчики заказов и устройств предварительно агрегировать в CTE, чтобы избежать размножения строк.

  ```sql
  WITH o AS (
    SELECT client_id, COUNT(*) AS n_orders
    FROM orders
    GROUP BY client_id
  ),
  d AS (
    SELECT owner_id AS client_id, COUNT(*) AS n_devices
    FROM devices
    WHERE owner_id IS NOT NULL
    GROUP BY owner_id
  )
  SELECT c.client_id,
         c.name,
         COALESCE(o.n_orders, 0) AS n_orders,
         COALESCE(d.n_devices, 0) AS n_devices
  FROM clients AS c
  LEFT JOIN o ON o.client_id = c.client_id
  LEFT JOIN d ON d.client_id = c.client_id
  WHERE NOT EXISTS (
    SELECT 1
    FROM orders AS op
    WHERE op.client_id = c.client_id
      AND op.status = 'paid'
  )
  ORDER BY c.client_id;
  ```
project_path: projects/day-03/d3-t1-no-paid-sql/project.yaml
~~~

#### 1.2. Оконные функции и ранжирование

#### 1.2.1. Агрегат без потери строк

##### Окно

Оконная функция вычисляет результат для каждой входной строки по связанным с ней строкам. `OVER ()` определяет окно на всей выборке после фильтрации и группировки.

```sql
SELECT order_id, SUM(amount_kopecks) OVER () AS total FROM orders;
```

| Вход | Результат |
|---|---|
| Суммы 2, 5, 6 | Итоги 13, 13, 13 |

##### Раздел

`PARTITION BY` разбивает вход на независимые части. В каждой части вычисление начинается заново.

```sql
SELECT order_id, SUM(amount_kopecks) OVER (PARTITION BY client_id) FROM orders;
```

| Вход | Результат |
|---|---|
| A: 2, 5 и B: 6 | 7, 7, 6 |

##### Порядок вычисления

Внутри окна `ORDER BY` задаёт последовательность вычисления. При уникальном ключе стандартная рамка суммы даёт накопление от начала раздела. Внешняя сортировка управляет только выводом.

```sql
SELECT order_id, SUM(amount_kopecks) OVER (ORDER BY order_id) FROM orders ORDER BY order_id DESC;
```

| Вход | Результат |
|---|---|
| Заказы 1 и 2 на 4 и 7 | (2, 11), (1, 4) |

##### Имя окна

`WINDOW` позволяет повторно использовать одно описание. Для фильтрации по вычисленному значению вынеси запрос в CTE, как в 1.1.1.

```sql
SELECT order_id, AVG(amount_kopecks) OVER w, MAX(amount_kopecks) OVER w
FROM orders WINDOW w AS (PARTITION BY client_id);
```

| Вход | Результат |
|---|---|
| Один клиент, 4 и 8 | Среднее 6, максимум 8 у обоих |

~~~ml
kind: task
id: d3-window-shape
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  Таблица `o(c,x)` содержит (1,3), (1,5), (2,7). Какой результат у `SELECT c,SUM(x) OVER (PARTITION BY c) FROM o ORDER BY c`?

  Выбери один вариант.
explanation: Окно сохраняет обе строки первого клиента. Без порядка сумма охватывает весь раздел.
options:
- id: '0'
  text: (1,8), (2,7)
- id: '1'
  text: (1,3), (1,8), (2,7)
- id: '2'
  text: (1,8), (1,8), (2,7)
correct:
- '2'
pool: practice
family: d3-window-shape
revision: 1
~~~

~~~ml
kind: task
id: d3-window-filter
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  В `o(id,x)` есть (1,5), (2,9). Для строк с x > 6 нужно вывести id и среднее по всей таблице. В каком порядке выполнить операции, чтобы получить (2,7)?

  Выбери один вариант.
explanation: WHERE до окна убирает пятёрку. Раздел по id изолирует девятку. Оба варианта дают 9.
options:
- id: '0'
  text: Вычислить оконное среднее, затем отфильтровать строки снаружи
- id: '1'
  text: Отобрать строки в WHERE и вычислить оконное среднее в том же SELECT
- id: '2'
  text: Разделить окно по id и отфильтровать строки снаружи
correct:
- '0'
pool: practice
family: d3-window-filter
revision: 1
~~~

~~~ml
kind: task
id: d3-client-window
skill: sql_analytics
type: project
difficulty: 2
prompt: |-
  В стартовом файле допущена ошибка. Найди и исправь её.

  В `orders(order_id, client_id, created_at, amount_kopecks, status)` для каждого заказа любого статуса выведи `order_id, total`, где `total` — сумма в копейках по всем заказам его клиента. Сортировка по возрастанию `order_id`.
explanation: |-
  Окно без сортировки охватывает весь раздел клиента.

  ```sql
  SELECT order_id, SUM(amount_kopecks) OVER (PARTITION BY client_id) AS total FROM orders ORDER BY order_id;
  ```
pool: practice
family: d3-client-window
revision: 1
project_path: projects/day-03/d3-client-window/project.yaml
~~~

~~~ml
kind: task
id: d3-paid-window
skill: sql_analytics
type: project
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  В `orders(order_id, client_id, created_at, amount_kopecks, status)` оставь заказы клиентов с минимум двумя оплатами. Выведи только оплаченные строки (`status='paid'`), для каждой `order_id, n_paid` — номер заказа и общее число оплат его клиента. Сортируй по возрастанию `order_id`.
explanation: |-
  Условие по статусу меняет вход окна. Условие по результату окна применяется снаружи.

  ```sql
  WITH w AS (SELECT order_id, COUNT(*) OVER (PARTITION BY client_id) AS n_paid
  FROM orders WHERE status='paid')
  SELECT order_id,n_paid FROM w WHERE n_paid>=2 ORDER BY order_id;
  ```
pool: practice
family: d3-paid-window
revision: 1
project_path: projects/day-03/d3-paid-window/project.yaml
~~~

#### 1.2.2. Последняя запись и первые N мест

##### Порядковый номер

`ROW_NUMBER()` нумерует строки с единицы. Дедупликация — выбор одного представителя для каждого ключа. При равных датах нужен дополнительный критерий, например больший уникальный номер.

```sql
SELECT order_id, ROW_NUMBER() OVER (
  PARTITION BY client_id ORDER BY created_at DESC, order_id DESC
) AS pos FROM orders;
```

| Вход | Результат |
|---|---|
| Одна дата, номера 4 и 8 | Номер 8 получает позицию 1 |

##### Место с пропусками

`RANK()` даёт одинаковым ключам место первой строки группы. Следующее место учитывает число уже пройденных строк.

```sql
SELECT RANK() OVER (ORDER BY amount_kopecks DESC) FROM orders;
```

| Вход | Результат |
|---|---|
| Суммы 8, 8, 6 | Места 1, 1, 3 |

##### Место без пропусков

`DENSE_RANK()` нумерует различные ключи подряд. Добавление уникального номера в ключ разрушает равенство сумм.

```sql
SELECT DENSE_RANK() OVER (ORDER BY amount_kopecks DESC) FROM orders;
```

| Вход | Результат |
|---|---|
| Суммы 8, 8, 6 | Места 1, 1, 2 |

~~~ml
kind: task
id: d3-t1-rank-single
revision: 2
skill: sql_analytics
type: single
difficulty: 1
prompt: |-
  В таблице с уникальным order_id у единственного клиента есть четыре заказа с суммами `100000`, `100000`, `55000`, `30000`. Нужно получить **все** заказы с двумя самыми крупными *различными* суммами (то есть оба заказа на `100000` и заказ на `55000`). Какую пару из оконной функции и внешнего фильтра нужно выбрать? В каждом варианте фильтр применяется к результату указанной функции.

  Выбери один вариант.
options:
- id: '0'
  text: '`ROW_NUMBER()` по убыванию суммы и `order_id`, затем `pos <= 2`.'
- id: '1'
  text: '`RANK()` по убыванию суммы, затем `r <= 2`.'
- id: '2'
  text: '`DENSE_RANK()` по убыванию суммы, затем `dr <= 2`.'
- id: '3'
  text: '`DENSE_RANK()` по убыванию суммы и уникальному `order_id`, затем `dr <= 2`.'
correct:
- '2'
explanation: Для 100000, 100000, 55000, 30000 плотные ранги DENSE_RANK() равны 1, 1, 2, 3, поэтому dr <= 2 сохранит нужные три строки. RANK() даст 1, 1, 3, 4 и потеряет 55000, а добавление уникального order_id в ORDER BY делает все строки различными.
pool: practice
family: d3-t1-rank-single
~~~

~~~ml
kind: task
id: d3-t1-rank-ties-predict
revision: 1
skill: sql_analytics
type: predict
difficulty: 1
prompt: 'В таблице заказов одного клиента четыре строки со значениями `amount_kopecks`: `200`, `150`, `150`, `90`. Вычисляется `RANK() OVER (ORDER BY amount_kopecks DESC)`. Какое целое число вернёт `RANK()` для строки со значением `90`? Введи одно целое число.'
expected: '4'
explanation: 200 получает ранг 1, обе строки со значением 150 получают ранг 2, позиция 3 пропускается, поэтому строка 90 получает ранг 4.
pool: practice
family: d3-t1-rank-ties-predict
~~~

~~~ml
kind: task
id: d3-t1-dedup-sql
family: d3-t1-dedup-sql
revision: 2
skill: sql_analytics
type: project
pool: practice
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Дана таблица заказов `orders(order_id, client_id, created_at, amount_kopecks, status)`.

  Для каждого `client_id`, у которого есть хотя бы один заказ (статус не фильтруется), оставь ровно одну строку — самый поздний заказ:
  - сначала по максимальному `created_at`;
  - при равенстве `created_at` — по максимальному `order_id`.

  Выведи столбцы `client_id`, `order_id`, `amount_kopecks` и отсортируй результат по `client_id` по возрастанию.
explanation: |-
  Чтобы выбрать целую строку без смешивания полей от разных записей, нумеруем заказы внутри каждого `client_id` через `ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY created_at DESC, order_id DESC)` и оставляем `rn = 1`.

  ```sql
  WITH ranked AS (
    SELECT client_id, order_id, amount_kopecks,
           ROW_NUMBER() OVER (
             PARTITION BY client_id
             ORDER BY created_at DESC, order_id DESC
           ) AS rn
    FROM orders
  )
  SELECT client_id, order_id, amount_kopecks
  FROM ranked
  WHERE rn = 1
  ORDER BY client_id;
  ```
project_path: projects/day-03/d3-t1-dedup-sql/project.yaml
~~~

~~~ml
kind: task
id: d3-t1-top2-tiebreak-sql
family: d3-t1-top2-tiebreak-sql
revision: 2
skill: sql_analytics
type: project
pool: practice
difficulty: 3
prompt: |-
  Напиши SQL-запрос с нуля.

  Дана таблица `orders(order_id, client_id, created_at, amount_kopecks, status)`.

  Для каждого клиента, у которого есть хотя бы один оплаченный заказ (`status = 'paid'`), отбери до двух крупнейших оплаченных заказов:
  - учитывай только `status = 'paid'` (фильтруй до нумерации);
  - внутри каждого `client_id` упорядочь по `amount_kopecks DESC`, а при ничьей — по `order_id DESC`;
  - оставь первые две строки (`rn <= 2`).

  По отобранным строкам посчитай для каждого клиента:
  - `client_id`
  - `top2_sum` — сумму `amount_kopecks`;
  - `n_top2` — число отобранных заказов (1 или 2);
  - `max_order_id` — максимальный `order_id` среди отобранных заказов.

  Отсортируй результат по `client_id` по возрастанию.
explanation: |-
  Фильтр `WHERE status = 'paid'` нужно применить внутри CTE до `ROW_NUMBER()`, иначе неоплаченные заказы займут места в топ-2. Дополнительный ключ `order_id DESC` гарантирует выбор наибольшего `order_id` при равных суммах.

  ```sql
  WITH ranked AS (
    SELECT order_id, client_id, amount_kopecks,
           ROW_NUMBER() OVER (
             PARTITION BY client_id
             ORDER BY amount_kopecks DESC, order_id DESC
           ) AS rn
    FROM orders
    WHERE status = 'paid'
  )
  SELECT client_id,
         SUM(amount_kopecks) AS top2_sum,
         COUNT(*) AS n_top2,
         MAX(order_id) AS max_order_id
  FROM ranked
  WHERE rn <= 2
  GROUP BY client_id
  ORDER BY client_id;
  ```
project_path: projects/day-03/d3-t1-top2-tiebreak-sql/project.yaml
~~~

#### 1.3. Рамки и соседние строки

#### 1.3.1. Строки, группы и календарное время

##### Рамка по позициям

Рамка — часть раздела, доступная агрегату для данной позиции. `ROWS` измеряет отступы в строках. `BETWEEN … AND …` задаёт обе границы включительно, `1 PRECEDING` — позицию на шаг раньше, `CURRENT ROW` — текущую.

```sql
SELECT SUM(value) OVER (ORDER BY measured_at, reading_id
 ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) FROM readings;
```

| Вход | Результат |
|---|---|
| Значения 2, 5, 8 | 2, 7, 13 |

##### Рамка по значению

`RANGE` при сортировке по времени включает все равные метки на границе. `UNBOUNDED PRECEDING` означает начало раздела. Это стандартная начальная граница для накопительной суммы.

```sql
SELECT SUM(value) OVER (ORDER BY measured_at
 RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) FROM readings;
```

~~~ml
kind: image
id: d3-fig-2
src: assets/day-03/frames.svg
alt: Накопительная сумма при равном времени. Обе рамки идут от начала до текущей позиции. RANGE по времени включает сразу обе строки 12:03.
caption: Обе рамки идут от начала до текущей позиции. RANGE по времени включает сразу обе строки 12:03.
~~~

##### Группы равных

`GROUPS` отсчитывает группы совпадающих ключей сортировки. Длина паузы между ними не влияет на отступ.

```sql
SELECT COUNT(*) OVER (ORDER BY measured_at
 GROUPS BETWEEN 1 PRECEDING AND CURRENT ROW) FROM readings;
```

| Вход | Результат |
|---|---|
| Метки 1, 1, 8, 9 | Размеры 2, 2, 3, 2 |

##### Исключение из рамки

`EXCLUDE` удаляет из готовой рамки текущую строку (CURRENT ROW), всю группу (GROUP), остальных равных (TIES) либо никого (NO OTHERS).

```sql
SELECT COUNT(*) OVER (ORDER BY measured_at
 GROUPS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW EXCLUDE TIES) FROM readings;
```

| Вход | Результат |
|---|---|
| Метки 1, 1, 8 | Счётчики 1, 1, 3 |

##### Сутки

`date` извлекает календарную дату из стандартной записи времени. После группировки по дате остаётся одна строка на представленные сутки.

```sql
SELECT date('2025-03-04 15:10');
```

| Вход | Результат |
|---|---|
| 4 марта в 15:10 | 2025-03-04 |

##### Числовая ось

`julianday` переводит дату в число суток от фиксированного начала. Для числового смещения RANGE в SQLite нужен один ключ сортировки. На полуночных датах разность равна числу календарных суток.

```sql
SELECT COUNT(*) OVER (ORDER BY julianday(date(created_at))
 RANGE BETWEEN 1 PRECEDING AND CURRENT ROW) FROM orders;
```

| Вход | Результат |
|---|---|
| Даты 1, 2, 6 мая | 1, 2, 1 |

~~~ml
kind: task
id: d3-t1-frame-predict
revision: 2
skill: sql_analytics
type: predict
difficulty: 2
prompt: |-
  Предскажи результат. Для клиента `1` в `orders` три строки. В скобках указаны amount_kopecks и created_at соответственно.

  `order_id = 1` (`55000`, `'2025-10-01 10:00'`), `order_id = 2` (`100000`, `'2025-10-03 14:30'`), `order_id = 3` (`100000`, `'2025-10-03 14:30'`). Вычисляется оконная сумма:

  ```sql
  SUM(amount_kopecks) OVER (
    PARTITION BY client_id
    ORDER BY created_at
    RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ) AS s_range
  ```

  Каково значение `s_range` в строке `order_id = 2`? Введи целое число.
expected: '255000'
explanation: Обе строки с created_at = '2025-10-03 14:30' (order_id 2 и 3) попадают в одну группу RANGE. Сумма равна 55000 + 100000 + 100000 = 255000.
pool: practice
family: d3-t1-frame-predict
~~~

~~~ml
kind: task
id: d3-t1-exclude-single
revision: 1
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  В таблице `readings` у устройства `10` есть две строки с одинаковой меткой `'2025-10-01 12:03'` (`value = 26` и `28.5`) и одна более ранняя строка `'2025-10-01 12:01'` (`value = 18`). Для строки с `value = 26` нужно посчитать сумму значений **строго более ранних** меток времени (получить `18.0`), используя окно по устройству с `ORDER BY measured_at` и рамку `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. Какую конструкцию `EXCLUDE` нужно добавить?

  Выбери один вариант.
options:
- id: '0'
  text: '`EXCLUDE CURRENT ROW`'
- id: '1'
  text: '`EXCLUDE GROUP`'
- id: '2'
  text: '`EXCLUDE TIES`'
- id: '3'
  text: '`EXCLUDE NO OTHERS`'
correct:
- '1'
explanation: EXCLUDE GROUP удаляет из рамки все строки с тем же значением ключа сортировки, что и у текущей (обе строки 12:03), оставляя только более раннюю строку 12:01 (18.0). EXCLUDE CURRENT ROW оставит 28.5, а EXCLUDE TIES оставит саму текущую строку 26.
pool: practice
family: d3-t1-exclude-single
~~~

~~~ml
kind: task
id: d3-prior-group
skill: sql_analytics
type: project
difficulty: 2
prompt: |-
  В стартовом файле допущена ошибка. Найди и исправь её.

  В `readings(reading_id, device_id, measured_at, value)` для каждого замера верни `reading_id, prior_sum` — сумму известных значений устройства за все строго более ранние метки. Если значений нет, оставь `NULL`. Сохрани замеры с пропусками. Порядок по возрастанию `reading_id`.
explanation: |-
  Из рамки уходят все одновременные измерения, включая текущую строку.

  ```sql
  SELECT reading_id, SUM(value) OVER (PARTITION BY device_id ORDER BY measured_at
   RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW EXCLUDE GROUP) AS prior_sum
  FROM readings ORDER BY reading_id;
  ```
pool: practice
family: d3-prior-group
revision: 1
project_path: projects/day-03/d3-prior-group/project.yaml
~~~

~~~ml
kind: task
id: d3-t1-rolling-sql
family: d3-t1-rolling-sql
revision: 2
skill: sql_analytics
type: project
pool: practice
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Дана таблица `orders(order_id, client_id, created_at, amount_kopecks, status)`. В один календарный день может быть несколько заказов; некоторые календарные дни могут быть пропущены.

  Учитывай только оплаченные заказы (`status = 'paid'`).
  1. Сверни `amount_kopecks` по каждому календарному дню `date(created_at)`.
  2. Для каждого дня посчитай скользящую сумму за три календарных дня `[day - 2 дня, day]` включительно (используй `RANGE` по `julianday(day)`, а не `ROWS`).
  3. Выведи столбцы `day`, `rolling_sum` и отсортируй по `day` по возрастанию.

  Выводи только даты с оплатами, суммируя по всем клиентам вместе.
explanation: |-
  `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` считает три последние строки и при пропуске дня захватывает слишком старые даты. Правильный способ — сначала агрегировать оплаты по `date(created_at)`, затем применить `RANGE BETWEEN 2 PRECEDING AND CURRENT ROW` с `ORDER BY julianday(day)`.

  ```sql
  WITH daily AS (
    SELECT date(created_at) AS day, SUM(amount_kopecks) AS amount
    FROM orders
    WHERE status = 'paid'
    GROUP BY date(created_at)
  )
  SELECT day,
         SUM(amount) OVER (
           ORDER BY julianday(day)
           RANGE BETWEEN 2 PRECEDING AND CURRENT ROW
         ) AS rolling_sum
  FROM daily
  ORDER BY day;
  ```
project_path: projects/day-03/d3-t1-rolling-sql/project.yaml
~~~

#### 1.3.2. Соседи в SQL и pandas

##### Предыдущая строка

`LAG(x)` возвращает x предыдущей строки раздела. Если предыдущая строка содержит NULL, поиск на этом заканчивается.

```sql
SELECT LAG(value) OVER (PARTITION BY device_id ORDER BY measured_at, reading_id) FROM readings;
```

| Вход | Результат |
|---|---|
| Значения 3, NULL, 9 | NULL, 3, NULL |

##### Следующая строка

`LEAD(x)` берёт следующую строку. В SQLite обе функции используют порядок раздела и игнорируют рамку. Поэтому ограничение рамки текущей строкой не защищает от чтения будущего.

```sql
SELECT LEAD(value) OVER (ORDER BY reading_id) FROM readings;
```

| Вход | Результат |
|---|---|
| Значения 3, 8, 9 | 8, 9, NULL |

##### Сдвиг в группе

В pandas таблица DataFrame хранит именованные столбцы. `sort_values` сортирует строки, `groupby` задаёт группы. После сортировки `shift(1)` переносит предыдущее значение на текущую позицию группы, а −1 читает следующее. `pd.isna` распознаёт пропуски, в том числе NaN.

```python
df = df.sort_values(["uid", "ts", "seq"])
prev = df.groupby("uid")["x"].shift(1)
```

| Вход | Результат |
|---|---|
| A: 5, 7 и B: 2 | NaN, 5, NaN |

~~~ml
kind: task
id: d3-lag-missing
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  Последовательность `(id,x)` одного датчика — (1,8), (2,NULL), (3,12). Сначала вычислили `LAG(x) OVER (ORDER BY id)`, затем снаружи убрали строки с пустым x. Какое предыдущее значение осталось у id=3?

  Выбери один вариант.
explanation: На этапе вычисления соседней была строка 2. Удаление строк после окна не пересчитывает соседей.
options:
- id: '0'
  text: '8'
- id: '1'
  text: 'NULL'
- id: '2'
  text: '12'
correct:
- '1'
pool: practice
family: d3-lag-missing
revision: 1
~~~

~~~ml
kind: task
id: d3-t1-window-multi
revision: 2
skill: sql_analytics
type: multi
difficulty: 2
prompt: |-
  У устройства пять замеров с уникальными reading_id и временем measured_at 12:01, 12:02, 12:03, 12:03, 12:04. В SQLite окно упорядочено по measured_at. Какие утверждения о соседях верны для `LAG(reading_id)` и `LEAD(reading_id)` без дополнительных аргументов?

  Выбери все верные варианты.
options:
- id: '0'
  text: Для 12:01 функция LAG вернёт NULL.
- id: '1'
  text: Для 12:04 функция LEAD вернёт NULL.
- id: '2'
  text: Внешняя сортировка по reading_id определит порядок соседей внутри окна.
- id: '3'
  text: Рамка до CURRENT ROW исключит доступ LEAD к следующей строке.
correct:
- '0'
- '1'
explanation: У краёв раздела сосед отсутствует. LAG и LEAD игнорируют рамку, а ничьи разрешает порядок внутри OVER.
pool: practice
family: d3-t1-window-multi
~~~

~~~ml
kind: task
id: d3-t1-lag-delta-sql
family: d3-t1-lag-delta-sql
revision: 2
skill: sql_analytics
type: project
pool: practice
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Дана таблица `readings(reading_id, device_id, measured_at, value)`.

  Для каждого замера с известным значением (`value IS NOT NULL`) вычисли:
  - `prev_value` — предыдущее известное значение этого же `device_id` при сортировке по `measured_at, reading_id` (у первого известного замера устройства — `NULL`);
  - `delta` — `ROUND(value - prev_value, 2)` (у первого известного замера — `NULL`).

  Строки с `value IS NULL` не должны участвовать в расчёте и выводе.
  Выведи столбцы `reading_id`, `device_id`, `prev_value`, `delta` и отсортируй по `device_id`, `measured_at`, `reading_id`.
explanation: |-
  Фильтр `WHERE value IS NOT NULL` нужно применить до оконной функции `LAG`, иначе пропуск перекроет предыдущее известное значение. Дополнительный ключ `reading_id` внутри `OVER (ORDER BY ...)` фиксирует порядок при равных `measured_at`.

  ```sql
  WITH x AS (
    SELECT reading_id, device_id, measured_at, value,
           LAG(value) OVER (
             PARTITION BY device_id
             ORDER BY measured_at, reading_id
           ) AS prev_value
    FROM readings
    WHERE value IS NOT NULL
  )
  SELECT reading_id, device_id, prev_value,
         ROUND(value - prev_value, 2) AS delta
  FROM x
  ORDER BY device_id, measured_at, reading_id;
  ```
project_path: projects/day-03/d3-t1-lag-delta-sql/project.yaml
~~~

~~~ml
kind: task
id: d3-t1-lag-shift-code
revision: 2
skill: sql_analytics
type: code
difficulty: 3
prompt: |-
  В стартовом файле допущены ошибки — найди и исправь их в функции `compare_lags(rows)`.

  Вход `rows` — список списков `[uid, ts, seq, x]`, где `uid` — строка, `ts` и `seq` — целые числа (ключ `(uid, ts, seq)` уникален), `x` — целое от `0` до `1000000`. Порядок строк во входе произвольный.

  Верни список из двух списков `[sql_prev, pandas_prev]` предыдущих значений `x` для каждого `uid` в порядке сортировки `(uid, ts, seq)`:
  - `sql_prev` вычислен через `LAG` в SQLite;
  - `pandas_prev` вычислен через `groupby("uid")["x"].shift(k)` в pandas с выбранным тобой сдвигом k;
  - для первой записи каждого `uid` в обоих списках стоит `None`.

  Убери чтение будущего и разреши ничьи по `seq` в обеих реализациях.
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
      import pandas as pd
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
      import pandas as pd
      df = pd.DataFrame(rows, columns=["uid", "ts", "seq", "x"])
      df = df.sort_values(['uid', 'ts', 'seq'])
      prev = df.groupby("uid")["x"].shift(1)
      return [sql, [None if pd.isna(v) else int(v) for v in prev]]
check:
  kind: calls
  function: compare_lags
  cases:
  - calls:
    - args:
      - - - B
          - 1
          - 1
          - 99
        - - A
          - 2
          - 2
          - 30
        - - A
          - 1
          - 1
          - 10
        - - A
          - 2
          - 1
          - 20
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - null
        - 10
        - 20
        - null
      - - null
        - 10
        - 20
        - null
  - calls:
    - args:
      - - - A
          - 2
          - 3
          - 7
        - - A
          - 2
          - 1
          - 0
        - - A
          - 2
          - 2
          - 8
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - null
        - 0
        - 8
      - - null
        - 0
        - 8
  - calls:
    - args:
      - - - B
          - 2
          - 1
          - 6
        - - A
          - 1
          - 1
          - 4
        - - B
          - 1
          - 1
          - 5
        - - A
          - 2
          - 1
          - 7
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - null
        - 4
        - null
        - 5
      - - null
        - 4
        - null
        - 5
  - calls:
    - args:
      - []
      save: res
    - args:
      - - - X
          - 1
          - 1
          - 1
        - - X
          - 2
          - 1
          - 2
      save: again
    assertions:
    - op: eq
      left: res
      value:
      - []
      - []
    - op: eq
      left: again
      value:
      - - null
        - 1
      - - null
        - 1
  - calls:
    - args:
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - []
      - []
explanation: На последовательности 10, 20, 30 сдвиг −1 и LEAD подставляют будущие значения 20, 30, None. Нужны LAG и shift(1), а также явный ключ сортировки по seq в обоих местах.
pool: practice
family: d3-t1-lag-shift-code
~~~

#### 1.4. Планы запросов и индексы

#### 1.4.1. Как SQLite читает данные

##### План

`EXPLAIN QUERY PLAN` показывает выбранный способ выполнения запроса. В четвёртом поле строки плана (detail) ищи SCAN — обход таблицы или индекса, SEARCH — поиск ограниченного подмножества. План не измеряет время.

```sql
EXPLAIN QUERY PLAN SELECT value FROM readings WHERE device_id=7;
```

| Вход | Результат |
|---|---|
| Без индекса по устройству | Возможен SCAN readings |

##### Индекс

Индекс хранит упорядоченные ключи со ссылками на строки. `CREATE INDEX` строит такую структуру. В составном индексе при равном первом поле порядок задаёт второе, затем третье. Дополнительная структура расходует место и требует обновлений при записи.

```sql
CREATE INDEX ix ON readings(device_id, measured_at, value);
```

| Вход | Результат |
|---|---|
| Ключи (2,1), (1,9), (1,3) | Порядок (1,3), (1,9), (2,1) |

##### Покрытие

Индекс называют покрывающим для данного запроса, если в нём есть все нужные поля. SQLite может показать USING COVERING INDEX даже при полном обходе. Формулировки зависят от версии, поэтому разбор текста здесь служит только учебной проверкой.

```sql
EXPLAIN QUERY PLAN SELECT value FROM readings WHERE device_id=7 AND measured_at IS NOT NULL;
```

| Вход | Результат |
|---|---|
| Индекс (device_id, measured_at, value) | Все нужные поля в индексе |

В Python `sqlite3.connect(":memory:")` открывает временную базу в памяти. `closing` из contextlib закрывает соединение при выходе из блока. `execute` выполняет один оператор, `executemany` повторяет его для набора строк. Знаки `?` связываются со значениями по порядку. В описании таблицы INTEGER означает целое, REAL — вещественное, TEXT — строку, PRIMARY KEY задаёт ключ, NOT NULL запрещает пропуск.

~~~ml
kind: task
id: d3-t1-plan-single
revision: 2
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  Для `SELECT value FROM readings WHERE device_id=7 AND measured_at>10 AND measured_at<20` SQLite показывает `SEARCH readings USING INDEX ix (device_id=? AND measured_at>? AND measured_at<?)`. Что устанавливает план?

  Выбери один вариант.
options:
- id: '0'
  text: Поиск использует только device_id.
- id: '1'
  text: Поиск ограничен устройством и диапазоном времени.
- id: '2'
  text: Индекс покрывает также поле value.
correct:
- '1'
explanation: В скобках перечислены ограничения поиска по двум ключам. План не сообщает фактическое время работы или число прочитанных строк.
pool: practice
family: d3-t1-plan-single
~~~

~~~ml
kind: task
id: d3-scan-index
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  В плане `SELECT k FROM t ORDER BY k` видна строка `SCAN t USING COVERING INDEX ix_k`. Как SQLite получает значения k?

  Выбери один вариант.
explanation: SCAN допускает полный обход индекса. COVERING означает, что все нужные поля есть в нём.
options:
- id: '0'
  text: Обходит индекс без обращения к таблице
- id: '1'
  text: Ищет одну запись по равенству ключа
- id: '2'
  text: Читает таблицу и сортирует её отдельно
correct:
- '0'
pool: practice
family: d3-scan-index
revision: 1
~~~

~~~ml
kind: task
id: d3-plan-detail
skill: sql_analytics
type: code
difficulty: 2
prompt: В стартовом коде допущена ошибка. Исправь функцию `access(details)`. На входе список строк поля `detail` плана SQLite с ключевыми словами в верхнем регистре. Оставь только строки, в которых первое слово равно `SCAN` или `SEARCH`. Верни список этих первых слов в исходном порядке с повторами. Пустые строки пропусти.
explanation: Поиск подстроки даёт ложное совпадение, если имя индекса содержит SCAN.
starter: |-
  def access(details):
      return [s.split()[0] for s in details if 'SCAN' in s or 'SEARCH' in s]
solution: |-
  def access(details):
      return [s.split()[0] for s in details if s.split() and s.split()[0] in ('SCAN','SEARCH')]
check:
  kind: calls
  function: access
  cases:
  - calls:
    - args:
      - - SCAN t
        - SEARCH u USING INDEX ix (k=?)
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - SCAN
      - SEARCH
  - calls:
    - args:
      - - ''
        - USE TEMP B-TREE FOR ORDER BY
        - SEARCH t USING INDEX SCAN_KEY
        - SEARCH z
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - SEARCH
      - SEARCH
  - calls:
    - args:
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value: []
  - calls:
    - args:
      - - MULTI-INDEX OR
        - INDEX SCAN_ID
        - SCAN a
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - SCAN
pool: practice
family: d3-plan-detail
revision: 1
~~~

~~~ml
kind: task
id: d3-t1-index-plan-code
revision: 1
skill: sql_analytics
type: code
difficulty: 2
prompt: |-
  Напиши с нуля функцию `inspect_index_effect(readings, device_id, start_ts, end_ts)`.

  Вход:
  - `readings` — список списков `[reading_id, device_id, measured_at, value]` (`reading_id`, `device_id` — целые, `measured_at` — строка ISO `'YYYY-MM-DD HH:MM'`, `value` — `float` или `None`);
  - `device_id` — целое число;
  - `start_ts`, `end_ts` — строки границ полуоткрытого интервала `[start_ts, end_ts)`.

  Порядок работы:
  1. Создай в памяти SQLite таблицу `readings(reading_id INTEGER PRIMARY KEY, device_id INTEGER NOT NULL, measured_at TEXT NOT NULL, value REAL)` и загрузи `readings`.
  2. Подготовь запрос: выбрать `value` для заданного `device_id`, `measured_at >= start_ts`, `measured_at < end_ts`, `value IS NOT NULL`, с сортировкой `ORDER BY measured_at, value`.
  3. Выполни `EXPLAIN QUERY PLAN` до создания индекса и проверь, содержит ли объединённый текст плана (столбец `detail`, индекс `3`) слово `"SCAN"`.
  4. Создай покрывающий индекс `CREATE INDEX ix_readings_dev_ts_val ON readings(device_id, measured_at, value)`.
  5. Выполни `EXPLAIN QUERY PLAN` после создания индекса и проверь наличие `"SEARCH"` и `"COVERING INDEX"` в тексте плана.
  6. Верни словарь:
     `{"before_has_scan": bool, "after_has_search": bool, "after_is_covering": bool, "values": [float, ...]}`.

  Образец данных для локальной проверки лежит в `courses/ML-Engineer/data/d3-t1-index-plan-code/readings.csv`.

  Для локального запуска сохрани файл рядом с CSV. Проверка передаёт аргументы напрямую.
  Номера замеров уникальны. Сопоставляй текст плана в верхнем регистре.
starter: |
  # Напишите решение здесь

  if __name__ == "__main__":
      import csv
      from pathlib import Path

      data_path = Path(__file__).resolve().parent / "readings.csv"
      if data_path.exists():
          with data_path.open(encoding="utf-8") as f:
              rows = list(csv.DictReader(f))
          print("Loaded rows:", len(rows), "sample:", rows[:2])
          # Пример локального запуска после реализации функции:
          # parsed = [[int(r["reading_id"]), int(r["device_id"]), r["measured_at"], None if r["value"] == "" else float(r["value"])] for r in rows]
          # print(inspect_index_effect(parsed, 10, "2025-10-01 12:00", "2025-10-01 12:05"))
solution: |
  import sqlite3
  from contextlib import closing


  def inspect_index_effect(readings, device_id, start_ts, end_ts):
      with closing(sqlite3.connect(":memory:")) as db:
          db.execute(
              "CREATE TABLE readings(reading_id INTEGER PRIMARY KEY, device_id INTEGER NOT NULL, measured_at TEXT NOT NULL, value REAL)"
          )
          db.executemany("INSERT INTO readings VALUES (?,?,?,?)", readings)
          q = """
              SELECT value
              FROM readings
              WHERE device_id = ?
                AND measured_at >= ?
                AND measured_at < ?
                AND value IS NOT NULL
              ORDER BY measured_at, value
          """
          before_plan = " ".join(
              row[3] for row in db.execute("EXPLAIN QUERY PLAN " + q, (device_id, start_ts, end_ts))
          ).upper()
          db.execute("CREATE INDEX ix_readings_dev_ts_val ON readings(device_id, measured_at, value)")
          after_plan = " ".join(
              row[3] for row in db.execute("EXPLAIN QUERY PLAN " + q, (device_id, start_ts, end_ts))
          ).upper()
          values = [float(r[0]) for r in db.execute(q, (device_id, start_ts, end_ts))]
          return {
              "before_has_scan": "SCAN" in before_plan,
              "after_has_search": "SEARCH" in after_plan,
              "after_is_covering": "COVERING INDEX" in after_plan,
              "values": values,
          }


  if __name__ == "__main__":
      import csv
      from pathlib import Path

      data_path = Path(__file__).resolve().parent / "readings.csv"
      if data_path.exists():
          with data_path.open(encoding="utf-8") as f:
              rows = list(csv.DictReader(f))
          print("Loaded rows:", len(rows), "sample:", rows[:2])
          # Пример локального запуска после реализации функции:
          parsed = [[int(r["reading_id"]), int(r["device_id"]), r["measured_at"], None if r["value"] == "" else float(r["value"])] for r in rows]
          print(inspect_index_effect(parsed, 10, "2025-10-01 12:00", "2025-10-01 12:05"))
check:
  kind: calls
  function: inspect_index_effect
  cases:
  - calls:
    - args:
      - - - 1
          - 10
          - 2025-10-01 12:01
          - 18.0
        - - 2
          - 10
          - 2025-10-01 12:02
          - null
        - - 3
          - 10
          - 2025-10-01 12:03
          - 26.0
        - - 4
          - 10
          - 2025-10-01 12:05
          - 30.0
        - - 5
          - 20
          - 2025-10-01 12:02
          - 40.0
      - 10
      - 2025-10-01 12:00
      - 2025-10-01 12:05
      save: res
    assertions:
    - op: eq
      left: res
      value:
        before_has_scan: true
        after_has_search: true
        after_is_covering: true
        values:
        - 18.0
        - 26.0
  - calls:
    - args:
      - - - 1
          - 10
          - 2025-10-01 12:01
          - 18.0
        - - 2
          - 10
          - 2025-10-01 12:02
          - null
      - 99
      - 2025-10-01 12:00
      - 2025-10-01 12:05
      save: res
    assertions:
    - op: eq
      left: res
      value:
        before_has_scan: true
        after_has_search: true
        after_is_covering: true
        values: []
  - calls:
    - args:
      - - - 1
          - 5
          - 2025-01-01 10:00
          - 3.0
        - - 2
          - 5
          - 2025-01-01 10:00
          - 1.0
        - - 3
          - 5
          - 2025-01-02 00:00
          - 5.0
      - 5
      - 2025-01-01 10:00
      - 2025-01-02 00:00
      save: res
    assertions:
    - op: eq
      left: res
      value:
        before_has_scan: true
        after_has_search: true
        after_is_covering: true
        values:
        - 1.0
        - 3.0
explanation: В учебной базе до создания индекса план показывает SCAN. Индекс (device_id, measured_at, value) позволяет искать по первому ключу и диапазону второго. Третье поле покрывает вывод. Такой план сам по себе ещё не доказывает ускорения.
pool: practice
family: d3-t1-index-plan-code
~~~

#### 1.4.2. Порядок полей и границы поиска

##### Префикс

Префикс — начало составного ключа. Для индекса (прибор, время, значение) равенство по прибору выделяет один участок. Внутри него легко задать диапазон времени. Без прибора одинаковые даты могут оказаться далеко друг от друга.

```sql
SELECT value FROM readings WHERE device_id=7 AND measured_at>='2025-03-01';
```

| Вход | Результат |
|---|---|
| Ключи (1,2), (1,8), (2,2) | Время 2 встречается в двух участках |

##### Граница без преобразования

Условие называют SARGable, если его можно использовать для ограничения поиска по индексу. При едином формате с ведущими нулями текстовые даты сортируются хронологически. Функция над ключом может помешать поиску по исходному полю. Полуоткрытый интервал включает начало и исключает конец.

```sql
SELECT value FROM readings WHERE device_id=7
 AND measured_at>='2025-03-01' AND measured_at<'2025-04-01';
```

| Вход | Результат |
|---|---|
| 31 марта 23:59:59 | Входит |
| 1 апреля 00:00 | Не входит |

~~~ml
kind: task
id: d3-t1-index-order-multi
revision: 1
skill: sql_analytics
type: multi
difficulty: 2
prompt: |-
  На таблице `readings(reading_id, device_id, measured_at, value)` создан единственный составной индекс `ix_dev_ts_val ON readings(device_id, measured_at, value)`. Отметь все верные утверждения для SQLite.
   Время хранится в формате YYYY-MM-DD HH:MM.
options:
- id: '0'
  text: Индекс покрывает `SELECT value FROM readings WHERE device_id=10 AND measured_at>'2025-10-01'`.
- id: '1'
  text: Фильтр только по measured_at задаёт единый непрерывный диапазон ключей при произвольном числе устройств.
- id: '2'
  text: Условие `date(measured_at)='2025-10-01'` само по себе не задаёт диапазон поиска по исходному ключу.
- id: '3'
  text: Запрос `SELECT value FROM readings WHERE device_id = 10` может использовать префикс этого индекса для `SEARCH`.
correct:
- '0'
- '2'
- '3'
explanation: Индекс упорядочен сначала по устройству. Интервал времени повторяется внутри каждого устройства. При равенстве по устройству доступен диапазон по исходному времени, а value уже в индексе.
pool: practice
family: d3-t1-index-order-multi
~~~

~~~ml
kind: task
id: d3-index-cover
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  В таблице `r(id INTEGER PRIMARY KEY,d,t,v)` единственный дополнительный индекс по (d,t). План запроса `SELECT v FROM r WHERE d=7 AND t>=20` использует этот индекс. Что изменится при добавлении v в конец индекса и сохранении того же способа поиска?

  Выбери один вариант.
explanation: Условие и число совпадений сохранятся. Значение v можно получить прямо из индекса.
options:
- id: '0'
  text: Уменьшится число подходящих строк
- id: '1'
  text: Исчезнет необходимость читать v из таблицы
- id: '2'
  text: Поиск начнётся с ограничения на v
correct:
- '1'
pool: practice
family: d3-index-cover
revision: 1
~~~

~~~ml
kind: task
id: d3-t1-sargable-sql
family: d3-t1-sargable-sql
revision: 1
skill: sql_analytics
type: project
pool: practice
difficulty: 2
prompt: |-
  В стартовом файле `query.sql` допущены ошибки — найди и исправь их.

  Дана таблица `readings(reading_id, device_id, measured_at, value)` с индексом `ix_readings_dev_ts ON readings(device_id, measured_at)`.

  Нужно выбрать все **известные** (`value IS NOT NULL`) показания устройства `device_id = 10` за календарный день `2025-10-01` (строго в полуоткрытом интервале `['2025-10-01 00:00', '2025-10-02 00:00')`), не оборачивая `measured_at` в функции (чтобы был возможен диапазонный `SEARCH` по индексу) и не захватывая полночь `2025-10-02 00:00`.

  Выведи столбцы `reading_id`, `measured_at`, `value` и отсортируй по `measured_at`, `reading_id`.

  Время хранится как YYYY-MM-DD HH:MM с возможными секундами.
explanation: |-
  BETWEEN включает правый конец. Задай строгую верхнюю границу и исключи неизвестные измерения. Сравнение исходного ключа сохраняет возможность поиска по диапазону.

  ```sql
  SELECT reading_id, measured_at, value FROM readings
  WHERE device_id=10 AND measured_at >= '2025-10-01 00:00'
    AND measured_at < '2025-10-02 00:00' AND value IS NOT NULL
  ORDER BY measured_at, reading_id;
  ```
project_path: projects/day-03/d3-t1-sargable-sql/project.yaml
~~~

~~~ml
kind: task
id: d3-day-span
skill: sql_analytics
type: project
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  В `readings(reading_id, device_id, measured_at, value)` время записано как `YYYY-MM-DD HH:MM` с возможными секундами. Для каждого устройства с известными показаниями в октябре 2025 года верни `device_id, n_known, peak` — число таких замеров и максимум `value`. Не применяй функции к `measured_at`. Сортировка по возрастанию `device_id`.
explanation: |-
  Полуоткрытая граница сохраняет и последнюю секунду месяца. Поскольку устройство не задано, первый столбец индекса не ограничен.

  ```sql
  SELECT device_id,COUNT(value) AS n_known,MAX(value) AS peak FROM readings
  WHERE measured_at >= '2025-10-01' AND measured_at < '2025-11-01' AND value IS NOT NULL
  GROUP BY device_id ORDER BY device_id;
  ```
pool: practice
family: d3-day-span
revision: 1
project_path: projects/day-03/d3-day-span/project.yaml
~~~

**Разбор и первоисточники.** SQLite — [соединения](https://www.sqlite.org/lang_select.html), [NOT IN](https://www.sqlite.org/lang_expr.html), [окна](https://www.sqlite.org/windowfunctions.html), [даты](https://www.sqlite.org/lang_datefunc.html), [индексы](https://www.sqlite.org/queryplanner.html), [чтение плана](https://www.sqlite.org/eqp.html). Практика развивает сюжеты [Customers Who Never Order](https://leetcode.com/problems/customers-who-never-order/) и [Rank Scores](https://leetcode.com/problems/rank-scores/). Данные и тесты составлены для тренажёра.

### Тема 2. Что было известно к моменту прогноза

#### 2.1. Исторический срез в SQLite

#### 2.1.1. Три времени события

##### Что попало в окно

Признак — величина, которую модель получает на входе. Утечка возникает, когда при обучении в неё попадает информация, недоступная в момент реального решения. Point-in-Time (PIT) означает восстановление состояния знаний на заданный момент t0 для каждого прогноза.

```sql
SELECT event_time FROM events WHERE event_time>=70 AND event_time<100;
```

| Вход | Результат |
|---|---|
| Сутки 69, 70, 99, 100 | В окне 70 и 99 |

##### Когда запись стала полезной

`event_time` — время события, `ingestion_time` — поступления записи в систему, `available_time` — готовности к использованию после обработки. В этом занятии публикация ровно в t0 доступна. Само событие для строго прошлой истории должно быть раньше t0.

```sql
SELECT event_time FROM events WHERE event_time>=70 AND event_time<100 AND available_time<=100;
```

| Вход | Результат |
|---|---|
| Событие 92, получено 93, готово 101 | В 100 ещё недоступно |

~~~ml
kind: image
id: d3-fig-3
src: assets/day-03/pit.svg
alt: Срез в момент 100 · история [70, 100). Для попадания в историю нужны обе проверки. Старая дата события не гарантирует своевременной публикации.
caption: Для попадания в историю нужны обе проверки. Старая дата события не гарантирует своевременной публикации.
~~~

~~~ml
kind: task
id: d3-t2-pit-single
revision: 2
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  Для прогноза в день `t0 = 100` и окна истории 30 дней событие должно удовлетворять условиям `t0 - 30 <= event_time < t0` и `available_time <= t0`. Какая пара `(event_time, available_time)` проходит оба ограничения?

  Выбери один вариант.
options:
- id: '0'
  text: (99, 101)
- id: '1'
  text: (100, 100)
- id: '2'
  text: (70, 100)
- id: '3'
  text: (69, 70)
correct:
- '2'
explanation: Начало окна 70 включено, доступность ровно в 100 разрешена. Пара (99, 101) ещё не поступила, (100, 100) лежит на исключённой правой границе, (69, 70) старше 30 дней.
pool: practice
family: d3-t2-pit-single
~~~

~~~ml
kind: task
id: d3-t2-timeline-predict
revision: 2
skill: point_in_time_features
type: predict
difficulty: 1
prompt: 'Предскажи результат. Для пациента зафиксированы две процедуры: `A` (`event_time = 80`, `available_time = 81`) и `B` (`event_time = 95`, `available_time = 102`). В историю за 30 дней для прогноза в момент `t0` попадают события с `t0 - 30 <= event_time < t0` и `available_time <= t0`. Сколько из процедур `A` и `B` попадёт в историю при прогнозе в день `t0 = 103`? Введи одно целое число.'
expected: '2'
explanation: При t0 = 103 окно истории — [73, 103). Обе даты событий (80 и 95) входят в окно, и обе записи уже доступны к дню 103 (81 <= 103 и 102 <= 103). Получаем 2.
pool: practice
family: d3-t2-timeline-predict
~~~

~~~ml
kind: task
id: d3-ready-ids
skill: point_in_time_features
type: code
difficulty: 2
prompt: В стартовом коде допущена ошибка. Исправь функцию `ready(rows, t0)`. Список `rows` содержит для одного объекта строки `[id, event, ingested, available]` из целых чисел. Время дано в сутках, `event <= ingested <= available`. Для целого `t0` верни по возрастанию список уникальных идентификаторов событий из `[t0-30,t0)`, доступных не позднее `t0`. Идентификаторы во входе уникальны.
explanation: Получение сырой записи ещё не означает готовность признака.
starter: |-
  def ready(rows,t0):
      return sorted(i for i,e,g,a in rows if t0-30<=e<t0 and g<=t0)
solution: |-
  def ready(rows,t0):
      return sorted(i for i,e,g,a in rows if t0-30<=e<t0 and a<=t0)
check:
  kind: calls
  function: ready
  cases:
  - calls:
    - args:
      - - - 3
          - 70
          - 80
          - 100
        - - 2
          - 99
          - 99
          - 101
        - - 1
          - 89
          - 93
          - 95
      - 100
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - 1
      - 3
  - calls:
    - args:
      - - - 1
          - 69
          - 69
          - 80
        - - 2
          - 100
          - 100
          - 100
      - 100
      save: res
    assertions:
    - op: eq
      left: res
      value: []
  - calls:
    - args:
      - []
      - 30
      save: res
    assertions:
    - op: eq
      left: res
      value: []
pool: practice
family: d3-ready-ids
revision: 1
~~~

~~~ml
kind: task
id: d3-t2-pit-code
revision: 2
skill: point_in_time_features
type: code
difficulty: 3
prompt: |-
  В стартовом файле допущены ошибки — найди и исправь их в функции `pit_features(predictions, events)`.

  Вход:
  - `predictions` — список списков `[prediction_id, patient_id, prediction_time]` (`prediction_id` уникален, дни целые, `patient_id` — строка);
  - `events` — список списков `[patient_id, event_time, available_time]` (каждая строка — отдельное событие, даже при совпадении времён).

  Верни список строк `[prediction_id, count_30d, last_event_time]` в порядке возрастания `prediction_id`, где учитываются только события того же пациента с `t0 - 30 <= event_time < t0` и `available_time <= t0`. Если подходящих событий нет — верни `0` и `None`. Сохрани все прогнозы, включая несколько прогнозов одного пациента.

  `prediction_id` — целое число. Момент `t0` равен `prediction_time` текущего прогноза.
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
    - args:
      - - - 1
          - A
          - 10
        - - 2
          - A
          - 12
        - - 3
          - B
          - 13
      - - - A
          - 8
          - 8
        - - A
          - 9
          - 11
        - - A
          - 10
          - 10
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 1
        - 8
      - - 2
        - 3
        - 10
      - - 3
        - 0
        - null
  - calls:
    - args:
      - - - 5
          - Z
          - 50
        - - 2
          - X
          - 50
      - - - X
          - 19
          - 20
        - - X
          - 20
          - 50
        - - X
          - 50
          - 50
        - - X
          - 49
          - 51
        - - X
          - 51
          - 51
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 2
        - 1
        - 20
      - - 5
        - 0
        - null
  - calls:
    - args:
      - - - 8
          - U
          - 90
        - - 3
          - U
          - 90
      - - - U
          - 89
          - 89
        - - U
          - 89
          - 90
        - - U
          - 89
          - 91
        - - V
          - 80
          - 80
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 3
        - 2
        - 89
      - - 8
        - 2
        - 89
  - calls:
    - args:
      - - - 4
          - a
          - 5
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 4
        - 0
        - null
  - calls:
    - args:
      - []
      - - - a
          - 1
          - 1
      save: res
    - args:
      - - - 1
          - X
          - 9
      - []
      save: again
    assertions:
    - op: eq
      left: res
      value: []
    - op: eq
      left: again
      value:
      - - 1
        - 0
        - null
  - calls:
    - args:
      - []
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value: []
explanation: Стартовый код пропускает задержки, включает день прогноза, не отсекает старую историю и считает строку без совпадений как 1. В ON задаём обе границы и время готовности, а COUNT(e.t) даёт 0 при пустой истории.
pool: practice
family: d3-t2-pit-code
~~~

#### 2.1.2. Одна строка на прогноз

##### Сколько было известно

Вернёмся к соединениям. Один прибор может иметь несколько прогнозов с разными историями. Группу определяет идентификатор прогноза. Временное условие в ON оставляет пустую историю в выборке.

```sql
SELECT p.prediction_id, COUNT(r.value) AS n
FROM predictions p LEFT JOIN readings r
 ON r.device_id=p.device_id AND r.measured_at<p.pred_time
GROUP BY p.prediction_id;
```

| Вход | Результат |
|---|---|
| Один замер в 5, прогнозы в 4 и 7 | Счётчики 0 и 1 |

##### Какая версия была последней

Если нужен один признак, сначала сформируй допустимые пары прогноза и события. Только затем применяй нумерацию из 1.2.2. Время публикации определяет доступность, время события — свежесть. SKU здесь означает код товара.

```sql
SELECT pid, price_id, ROW_NUMBER() OVER (
 PARTITION BY pid ORDER BY event_day DESC, price_id DESC
) AS pos FROM eligible;
```

| Вход | Результат |
|---|---|
| Допустимые пары (дата, id): (5,8), (5,9) | Первая позиция у (5,9) |

##### Пары в pandas

`merge` сопоставляет строки по равенству ключа. В режиме left сохраняются все левые строки. При m прогнозах и n ценах одного товара может возникнуть m × n пар. Такой приём удобен для маленьких таблиц.

```python
pairs = forecasts.merge(prices, on="sku", how="left")
```

| Вход | Результат |
|---|---|
| Два прогноза и четыре цены | Восемь пар |

##### Отбор после сортировки

`drop_duplicates` оставляет одного представителя для каждого ключа. Сначала отфильтруй пары, затем отсортируй их с нужным приоритетом. `keep="first"` оставляет первую. Верни результат к полному перечню прогнозов.

```python
best = eligible.drop_duplicates(subset=["pid"], keep="first")
```

| Вход | Результат |
|---|---|
| После сортировки pid 4, 4, 7 | Останутся первый 4 и 7 |

~~~ml
kind: task
id: d3-prediction-key
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  Для прибора A прогнозы с id 1 и 2 сделаны в моменты 5 и 9. Измерения в 3 и 7 доступны сразу. Нужно получить числа измерений строго до каждого прогноза, включая нули. Как организовать подсчёт?

  Выбери один вариант.
explanation: Первому прогнозу доступен один замер, второму два. Группировка по прибору смешивает срезы. Считать нужно непустые ключи измерений.
options:
- id: '0'
  text: Соединить слева по прибору и времени, группировать по прибору
- id: '1'
  text: Соединить слева по прибору и времени, группировать по id прогноза
- id: '2'
  text: Сначала посчитать все замеры прибора и присоединить итог по прибору
correct:
- '1'
pool: practice
family: d3-prediction-key
revision: 1
~~~

~~~ml
kind: task
id: d3-t2-filter-order-single
revision: 1
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  В журнале цен товара есть две записи: `(event_day = 8, available_day = 8, price = 100)` и `(event_day = 9, available_day = 11, price = 120)`. Для прогноза в день `t0 = 10` аналитик сначала выбрал строку с максимальным `event_day < 10`, а затем отфильтровал `available_day <= 10`. Что произойдёт?

  Выбери один вариант.
options:
- id: '0'
  text: Останется только цена 100.
- id: '1'
  text: Останется только цена 120.
- id: '2'
  text: Не останется ни одной цены.
correct:
- '2'
explanation: На первом шаге выбралась строка дня 9 (цена 120), а на втором она была отброшена из-за available_day = 11 > 10. Доступная цена 100 от дня 8 уже отсеялась раньше. Фильтр available_day <= t0 обязан идти до выбора максимума.
pool: practice
family: d3-t2-filter-order-single
~~~

~~~ml
kind: task
id: d3-t2-pit-sql
family: d3-t2-pit-sql
revision: 2
skill: point_in_time_features
type: project
pool: practice
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Даны таблицы `predictions(prediction_id, device_id, pred_time)` и `readings(reading_id, device_id, measured_at, value)`, где показание доступно сразу в момент измерения.

  Для каждого прогноза из `predictions` посчитай:
  - `n_known` — число показаний того же `device_id` с `measured_at < pred_time` и `value IS NOT NULL`;
  - `avg_value` — их среднее, округлённое до 2 знаков (`ROUND(AVG(value), 2)`).

  Прогноз без подходящих показаний обязан остаться в результате с `n_known = 0` и `avg_value = NULL`.
  Выведи столбцы `prediction_id`, `n_known`, `avg_value` и отсортируй по `prediction_id`.

  Время записано в едином формате YYYY-MM-DD HH:MM. prediction_id уникален.
explanation: |-
  Оба условия (`r.measured_at < p.pred_time` и `r.value IS NOT NULL`) ставим в `ON` левого соединения, чтобы не потерять прогнозы без истории. `COUNT(r.value)` вернёт `0`, а `AVG(r.value)` — `NULL`.

  ```sql
  SELECT p.prediction_id,
         COUNT(r.value) AS n_known,
         ROUND(AVG(r.value), 2) AS avg_value
  FROM predictions AS p
  LEFT JOIN readings AS r
    ON r.device_id = p.device_id
   AND r.measured_at < p.pred_time
   AND r.value IS NOT NULL
  GROUP BY p.prediction_id
  ORDER BY p.prediction_id;
  ```
project_path: projects/day-03/d3-t2-pit-sql/project.yaml
~~~

~~~ml
kind: task
id: d3-t2-pit-latest-sql
family: d3-t2-pit-latest-sql
revision: 1
skill: point_in_time_features
type: project
pool: practice
difficulty: 3
prompt: |-
  Напиши SQL-запрос с нуля.

  Даны таблицы `predictions(prediction_id, sku, pred_day)` и `prices(price_id, sku, event_day, available_day, price)`.

  Для каждого прогноза из `predictions` найди последнюю доступную цену того же `sku`, удовлетворяющую всем трём условиям:
  - `event_day >= pred_day - 30`;
  - `event_day < pred_day`;
  - `available_day <= pred_day`.

  Среди допустимых кандидатов выбери одну строку с максимальным `event_day`, а при ничьей по `event_day` — с максимальным `price_id`.
  Если подходящих цен нет, прогноз должен остаться в результате со значением `price = NULL`.

  Выведи столбцы `prediction_id`, `price` и отсортируй по `prediction_id` по возрастанию.

  Все даты — целые номера суток. Идентификаторы прогнозов и цен уникальны в своих таблицах.
explanation: |-
  Сначала отбираем только допустимых кандидатов (включая `available_day <= pred_day`), нумеруем их внутри каждого `prediction_id` по `event_day DESC, price_id DESC` и присоединяем `rn = 1` обратно к `predictions` через `LEFT JOIN`.

  ```sql
  WITH ranked AS (
    SELECT p.prediction_id,
           pr.price,
           ROW_NUMBER() OVER (
             PARTITION BY p.prediction_id
             ORDER BY pr.event_day DESC, pr.price_id DESC
           ) AS rn
    FROM predictions AS p
    JOIN prices AS pr
      ON pr.sku = p.sku
     AND pr.event_day >= p.pred_day - 30
     AND pr.event_day <  p.pred_day
     AND pr.available_day <= p.pred_day
  )
  SELECT p.prediction_id,
         r.price
  FROM predictions AS p
  LEFT JOIN ranked AS r
    ON r.prediction_id = p.prediction_id
   AND r.rn = 1
  ORDER BY p.prediction_id;
  ```
project_path: projects/day-03/d3-t2-pit-latest-sql/project.yaml
~~~

~~~ml
kind: task
id: d3-t2-pit-pandas-code
revision: 1
skill: point_in_time_features
type: code
difficulty: 3
prompt: |-
  Напиши с нуля функцию `build_pit_prices_pandas(predictions, prices, lookback_days=30)` с использованием `pandas`.

  Вход:
  - `predictions` — список списков `[prediction_id, sku, pred_day]` (`prediction_id`, `pred_day` — целые, `sku` — строка);
  - `prices` — список списков `[price_id, sku, event_day, available_day, price]` (`price_id`, `event_day`, `available_day` — целые, `price` — `float`);
  - `lookback_days` — целое число (по умолчанию `30`).

  Для каждого прогноза:
  1. Отбери кандидатов того же `sku`, у которых одновременно `event_day >= pred_day - lookback_days`, `event_day < pred_day` и `available_day <= pred_day`.
  2. Выбери ровно одного кандидата с максимальным `(event_day, price_id)`.
  3. Сохрани все `prediction_id` (если кандидатов нет — `price` равен `None`).

  Верни список строк `[prediction_id, price_or_None]` (где `price` округлён до 2 знаков) в порядке возрастания `prediction_id`.

  Образцы данных для локальной проверки лежат в `courses/ML-Engineer/data/d3-t2-pit-pandas-code/`.

  Идентификаторы прогнозов и цен уникальны в своих таблицах, окно положительно. Округление через `round(float(price), 2)`. Допустимы пустые списки.
  Для локального запуска сохрани файл рядом с CSV. Проверка передаёт аргументы напрямую. Идентификаторы и даты — целые числа от 0 до 10⁹.
starter: |
  # Напишите решение здесь

  if __name__ == "__main__":
      from pathlib import Path
      import pandas as pd

      base = Path(__file__).resolve().parent
      p_file, pr_file = base / "predictions.csv", base / "prices.csv"
      if p_file.exists() and pr_file.exists():
          print("predictions:\n", pd.read_csv(p_file).head(3))
          print("prices:\n", pd.read_csv(pr_file).head(3))
          # Пример локального запуска после реализации функции:
          # p_rows = pd.read_csv(p_file).values.tolist()
          # pr_rows = pd.read_csv(pr_file).values.tolist()
          # print(build_pit_prices_pandas(p_rows, pr_rows, 30))
solution: |
  import pandas as pd


  def build_pit_prices_pandas(predictions, prices, lookback_days=30):
      if not predictions:
          return []
      p_df = pd.DataFrame(predictions, columns=["prediction_id", "sku", "pred_day"])
      pr_df = pd.DataFrame(prices, columns=["price_id", "sku", "event_day", "available_day", "price"])
      if pr_df.empty:
          return [[int(pid), None] for pid in sorted(p_df["prediction_id"].tolist())]
      joined = p_df.merge(pr_df, on="sku", how="left")
      valid = joined[
          (joined["event_day"] >= joined["pred_day"] - lookback_days)
          & (joined["event_day"] < joined["pred_day"])
          & (joined["available_day"] <= joined["pred_day"])
      ].sort_values(["prediction_id", "event_day", "price_id"], ascending=[True, False, False])
      best = valid.drop_duplicates(subset=["prediction_id"], keep="first")[["prediction_id", "price"]]
      out = p_df[["prediction_id"]].merge(best, on="prediction_id", how="left").sort_values("prediction_id")
      return [
          [int(row.prediction_id), None if pd.isna(row.price) else round(float(row.price), 2)]
          for row in out.itertuples(index=False)
      ]


  if __name__ == "__main__":
      from pathlib import Path
      import pandas as pd

      base = Path(__file__).resolve().parent
      p_file, pr_file = base / "predictions.csv", base / "prices.csv"
      if p_file.exists() and pr_file.exists():
          print("predictions:\n", pd.read_csv(p_file).head(3))
          print("prices:\n", pd.read_csv(pr_file).head(3))
          # Пример локального запуска после реализации функции:
          p_rows = pd.read_csv(p_file).values.tolist()
          pr_rows = pd.read_csv(pr_file).values.tolist()
          print(build_pit_prices_pandas(p_rows, pr_rows, 30))
check:
  kind: calls
  function: build_pit_prices_pandas
  cases:
  - calls:
    - args:
      - - - 1
          - A
          - 10
        - - 2
          - A
          - 12
        - - 3
          - B
          - 50
        - - 4
          - C
          - 40
      - - - 1
          - A
          - 8
          - 8
          - 100.0
        - - 2
          - A
          - 9
          - 11
          - 120.0
        - - 3
          - A
          - 10
          - 10
          - 130.0
        - - 4
          - B
          - 19
          - 20
          - 50.0
        - - 5
          - B
          - 20
          - 50
          - 60.0
        - - 6
          - B
          - 49
          - 51
          - 70.0
        - - 7
          - C
          - 5
          - 5
          - 99.0
      - 30
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 100.0
      - - 2
        - 130.0
      - - 3
        - 60.0
      - - 4
        - null
  - calls:
    - args:
      - - - 10
          - X
          - 100
        - - 11
          - Y
          - 100
      - - - 1
          - X
          - 95
          - 95
          - 20.0
        - - 2
          - X
          - 95
          - 98
          - 25.0
        - - 3
          - X
          - 99
          - 101
          - 99.0
      - 30
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 10
        - 25.0
      - - 11
        - null
  - calls:
    - args:
      - - - 2
          - A
          - 10
        - - 1
          - A
          - 5
      - []
      - 30
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - null
      - - 2
        - null
  - calls:
    - args:
      - []
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value: []
  - calls:
    - args:
      - - - 1
          - A
          - 20
      - - - 8
          - A
          - 16
          - 17
          - 5.0
        - - 2
          - A
          - 16
          - 18
          - 8.0
        - - 9
          - A
          - 19
          - 21
          - 6.0
      - 4
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 5.0
explanation: При двух временных осях сначала отбираются все допустимые пары (prediction_id, price), затем выбирается максимум по (event_day, price_id), и результат левым соединением возвращается к исходному списку prediction_id.
pool: practice
family: d3-t2-pit-pandas-code
~~~

#### 2.2. Поиск назад и скользящие окна в pandas

#### 2.2.1. Последняя котировка

##### Соединение по близости

`pd.merge_asof` подбирает к каждой левой строке одну правую по упорядоченному числовому или временному ключу. Обе таблицы сортируют глобально по времени. `on` задаёт общее поле, `left_on` и `right_on` — разные имена. Режим backward берёт последнее время не позже левого, nearest — ближайшее с любой стороны.

```python
out = pd.merge_asof(left, right, on="ms", direction="backward")
```

| Вход | Результат |
|---|---|
| Сделка в 12, котировки 8 и 13 | backward даёт 8, nearest даёт 13 |

##### Границы совпадения

Тикер — код инструмента. Котировка содержит цену покупки bid. `by` требует одинакового тикера, `allow_exact_matches=False` исключает равенство времени, `tolerance` ограничивает расстояние включительно. Здесь ms означает миллисекунды. При задержках публикации вернись к двум проверкам из 2.1.

```python
out = pd.merge_asof(left, right, on="ms", by="ticker",
                    direction="backward", tolerance=4,
                    allow_exact_matches=False)
```

| Вход | Результат |
|---|---|
| Сделка в 10, цены в 6 и 10 | При одном тикере подходит 6 |

~~~ml
kind: task
id: d3-t2-asof-predict
revision: 1
skill: point_in_time_features
type: predict
difficulty: 1
prompt: 'Предскажи результат. Для тикера `MSFT` в `quotes` есть три котировки: `(ms=23, bid=51.95)`, `(ms=30, bid=51.97)`, `(ms=41, bid=51.99)`. Обе таблицы отсортированы по ms. Выполняется `pd.merge_asof` для сделки `(ticker=''MSFT'', ms=38)` с параметрами `on=''ms''`, `by=''ticker''`, `direction=''backward''`, `allow_exact_matches=False`, `tolerance=10`. Какое значение `bid` будет сопоставлено сделке? Введи десятичное число с точкой.'
expected: '51.97'
explanation: Котировка 41 мс из будущего и отсекается direction='backward'. Ближайшая прошедшая — 30 мс (bid = 51.97), разница 38 - 30 = 8 <= 10 укладывается в tolerance.
pool: practice
family: d3-t2-asof-predict
~~~

~~~ml
kind: task
id: d3-t2-asof-params-multi
revision: 1
skill: point_in_time_features
type: multi
difficulty: 2
prompt: При соединении таблицы сделок `trades(ticker, ms)` и котировок `quotes(ticker, ms, bid)` через `pd.merge_asof(trades, quotes, on="ms", by="ticker")` для целочисленных меток времени в миллисекундах отметь все верные утверждения.
options:
- id: '0'
  text: Параметр `direction='nearest'` может подтянуть котировку из будущего.
- id: '1'
  text: Сортировка сначала по тикеру, затем по времени всегда достаточна.
- id: '2'
  text: При `allow_exact_matches=False` и `direction='backward'` котировка с тем же `ms`, что у сделки, игнорируется.
- id: '3'
  text: При `tolerance=10` разница ровно 10 мс исключает совпадение.
correct:
- '0'
- '2'
explanation: Поиск nearest допускает будущее. Время должно возрастать глобально. При backward запрет равенства исключает текущую метку, а граница допуска включена.
pool: practice
family: d3-t2-asof-params-multi
~~~

~~~ml
kind: task
id: d3-asof-basic
skill: point_in_time_features
type: code
difficulty: 2
prompt: Напиши с нуля функцию `last_ms(left, right)` с `pd.merge_asof`. Для одного инструмента даны два непустых отсортированных по возрастанию списка целых миллисекунд, сделки и котировки соответственно. Для каждой сделки верни время последней котировки не позднее сделки или `None`. Ответ — список в порядке сделок, повторы сохраняй. Времена находятся в пределах от 0 до 10⁹.
explanation: При совпадении времён допустима сама правая точка. До первой котировки совпадения нет.
starter: |
  # Напишите решение здесь
solution: |-
  import pandas as pd
  def last_ms(left,right):
      x=pd.merge_asof(pd.DataFrame({'t':left}),pd.DataFrame({'q':right}),left_on='t',right_on='q',direction='backward')
      return [None if pd.isna(v) else int(v) for v in x.q]
check:
  kind: calls
  function: last_ms
  cases:
  - calls:
    - args:
      - - 1
        - 4
        - 4
        - 6
      - - 2
        - 4
        - 7
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - null
      - 4
      - 4
      - 4
  - calls:
    - args:
      - - 3
        - 8
      - - 1
        - 2
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - 2
      - 2
  - calls:
    - args:
      - - 5
      - - 6
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - null
pool: practice
family: d3-asof-basic
revision: 1
~~~

~~~ml
kind: task
id: d3-t2-asof-code
revision: 1
skill: point_in_time_features
type: code
difficulty: 2
prompt: |-
  В стартовом файле допущена ошибка. Найди и исправь её в функции `join_quotes_asof(trades, quotes, tolerance_ms)`.

  Вход:
  - `trades` — список списков `[trade_id, ticker, ms]` (`trade_id`, `ms` — целые, `ticker` — строка);
  - `quotes` — список списков `[ticker, ms, bid]` (`ms` — целое, `bid` — `float`);
  - `tolerance_ms` — целое число (максимальная допустимая давность котировки в мс).

  Для каждой сделки найди последнюю котировку того же тикера **строго раньше** `ms` сделки в пределах `tolerance_ms` через `pd.merge_asof`. Верни список строк `[trade_id, bid_or_None]` (где `bid` округлён до 2 знаков, либо `None`, если совпадения нет), отсортированный по возрастанию `trade_id`.

  Образцы данных для локальной проверки лежат в `courses/ML-Engineer/data/d3-t2-asof-code/`.

  Ключи `trade_id` и `(ticker, ms)` котировок уникальны. Допуск неотрицателен, граница включена. Округление через `round(float(bid), 2)`. Оба списка могут быть пустыми.
  Для локального запуска сохрани файл рядом с CSV. Проверка передаёт аргументы напрямую.
starter: |
  import pandas as pd


  def join_quotes_asof(trades, quotes, tolerance_ms):
      if not trades:
          return []
      t_df = pd.DataFrame(trades, columns=["trade_id", "ticker", "ms"]).sort_values("ms")
      q_df = pd.DataFrame(quotes, columns=["ticker", "ms", "bid"]).sort_values("ms")
      if q_df.empty:
          return [[int(tid), None] for tid in sorted(t_df["trade_id"].tolist())]
      merged = pd.merge_asof(
          t_df,
          q_df,
          on="ms",
          by="ticker",
          direction="nearest",
          allow_exact_matches=False,
          tolerance=tolerance_ms,
      ).sort_values("trade_id")
      return [
          [int(row.trade_id), None if pd.isna(row.bid) else round(float(row.bid), 2)]
          for row in merged.itertuples(index=False)
      ]


  if __name__ == "__main__":
      from pathlib import Path

      base = Path(__file__).resolve().parent
      t_file, q_file = base / "trades.csv", base / "quotes.csv"
      if t_file.exists() and q_file.exists():
          t_rows = pd.read_csv(t_file).values.tolist()
          q_rows = pd.read_csv(q_file).values.tolist()
          print(join_quotes_asof(t_rows, q_rows, 10))
solution: |
  import pandas as pd


  def join_quotes_asof(trades, quotes, tolerance_ms):
      if not trades:
          return []
      t_df = pd.DataFrame(trades, columns=["trade_id", "ticker", "ms"]).sort_values("ms")
      q_df = pd.DataFrame(quotes, columns=["ticker", "ms", "bid"]).sort_values("ms")
      if q_df.empty:
          return [[int(tid), None] for tid in sorted(t_df["trade_id"].tolist())]
      merged = pd.merge_asof(
          t_df,
          q_df,
          on="ms",
          by="ticker",
          direction="backward",
          allow_exact_matches=False,
          tolerance=tolerance_ms,
      ).sort_values("trade_id")
      return [
          [int(row.trade_id), None if pd.isna(row.bid) else round(float(row.bid), 2)]
          for row in merged.itertuples(index=False)
      ]


  if __name__ == "__main__":
      from pathlib import Path

      base = Path(__file__).resolve().parent
      t_file, q_file = base / "trades.csv", base / "quotes.csv"
      if t_file.exists() and q_file.exists():
          t_rows = pd.read_csv(t_file).values.tolist()
          q_rows = pd.read_csv(q_file).values.tolist()
          print(join_quotes_asof(t_rows, q_rows, 10))
check:
  kind: calls
  function: join_quotes_asof
  cases:
  - calls:
    - args:
      - - - 1
          - MSFT
          - 23
        - - 2
          - MSFT
          - 38
        - - 3
          - GOOG
          - 40
      - - - MSFT
          - 23
          - 51.95
        - - MSFT
          - 30
          - 51.97
        - - MSFT
          - 41
          - 51.99
        - - GOOG
          - 37
          - 150.5
      - 10
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - null
      - - 2
        - 51.97
      - - 3
        - 150.5
  - calls:
    - args:
      - - - 1
          - MSFT
          - 38
        - - 2
          - MSFT
          - 45
      - - - MSFT
          - 30
          - 51.97
        - - MSFT
          - 41
          - 51.99
      - 7
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - null
      - - 2
        - 51.99
  - calls:
    - args:
      - - - 2
          - A
          - 10
        - - 1
          - A
          - 5
      - []
      - 5
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - null
      - - 2
        - null
  - calls:
    - args:
      - []
      - []
      - 1
      save: res
    assertions:
    - op: eq
      left: res
      value: []
  - calls:
    - args:
      - - - 2
          - B
          - 8
        - - 1
          - A
          - 6
      - - - A
          - 3
          - 4.125
        - - B
          - 8
          - 7.0
      - 3
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 4.12
      - - 2
        - null
  - calls:
    - args:
      - - - 1
          - Z
          - 1
      - []
      - 1
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - null
explanation: Режим nearest допускает будущие котировки. При backward и запрете точных совпадений поиск идёт строго назад. Допуск проверяется в миллисекундах.
pool: practice
family: d3-t2-asof-code
~~~

#### 2.2.2. Окно по длительности

##### Календарный индекс

Series — одномерный ряд с метками позиций. Для календарного окна `pd.to_datetime` преобразует текстовые даты в даты pandas. Передай их как индекс ряда в хронологическом порядке.

```python
dates = pd.to_datetime(["2025-04-01", "2025-04-05"])
s = pd.Series([4, 6], index=dates)
```

| Вход | Результат |
|---|---|
| Две соседние позиции | Между ними четверо суток |

##### Скользящая сумма

`rolling` строит окно для каждой позиции. Число задаёт количество наблюдений, строка `"3D"` — трое суток. `closed="left"` включает только левый край, right — только правый, both — оба, neither — ни один. `min_periods` задаёт минимум известных значений для результата.

```python
history = s.rolling("3D", closed="left", min_periods=1).sum()
```

| Вход | Результат |
|---|---|
| Ряд из предыдущего примера | NaN, NaN |

##### Пустое окно

`fillna` заменяет пропуски. Записывай ноль только при известной полноте журнала. Для нескольких магазинов повторяй расчёт внутри каждой группы. При одинаковых метках сначала уточни, нужна ли одна строка на дату или на транзакцию.

```python
totals = history.fillna(0)
```

| Вход | Результат |
|---|---|
| NaN, 5 | 0, 5 |

~~~ml
kind: task
id: d3-rolling-gap
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  У магазина продажи 1, 2 и 6 мая равны 3, 5 и 7. Что даст на 6 мая `s.rolling(2, closed="left", min_periods=1).sum()` вместо суммы за две предыдущие календарные даты?

  Выбери один вариант.
explanation: Целое окно берёт два предыдущих наблюдения. В календарном интервале [4 мая,6 мая) нет строк.
options:
- id: '0'
  text: '0'
- id: '1'
  text: '8'
- id: '2'
  text: '12'
correct:
- '1'
pool: practice
family: d3-rolling-gap
revision: 1
~~~

~~~ml
kind: task
id: d3-rolling-bound
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  Датированный ряд продаж за 1, 3 и 4 мая равен 2, 5 и 11. Нужна сумма за [1 мая,4 мая) в строке 4 мая. Какое значение переменной `mode` у `s.rolling("3D", closed=mode).sum()` даст 7?

  Выбери один вариант.
explanation: Только левая граница включена. При обеих границах в сумму войдёт и 11.
options:
- id: '0'
  text: '`"right"`'
- id: '1'
  text: '`"both"`'
- id: '2'
  text: '`"left"`'
- id: '3'
  text: '`"neither"`'
correct:
- '2'
pool: practice
family: d3-rolling-bound
revision: 1
~~~

~~~ml
kind: task
id: d3-rolling-days
skill: point_in_time_features
type: code
difficulty: 2
prompt: В стартовом коде допущена ошибка. Исправь функцию `history(days, values)` через `Series.rolling`. Даны два списка одной длины для одного магазина. `days` — даты в формате `YYYY-MM-DD`, строго возрастают, возможны пропуски дат. `values` — целые продажи от 0 до 1000. Для каждой даты t верни сумму за `[t−3 суток,t)`. Ответ — список целых в исходном порядке. Без истории пиши 0, при пустом вводе верни `[]`.
explanation: Окно задано длительностью. Левая граница включена, текущая строка исключена.
starter: |-
  import pandas as pd
  def history(days,values):
      s=pd.Series(values,index=pd.to_datetime(days),dtype=float)
      return s.rolling(3,closed='left',min_periods=1).sum().fillna(0).astype(int).tolist()
solution: |-
  import pandas as pd
  def history(days,values):
      s=pd.Series(values,index=pd.to_datetime(days),dtype=float)
      return s.rolling('3D',closed='left',min_periods=1).sum().fillna(0).astype(int).tolist()
check:
  kind: calls
  function: history
  cases:
  - calls:
    - args:
      - - '2025-01-01'
        - '2025-01-02'
        - '2025-01-04'
        - '2025-01-08'
      - - 2
        - 5
        - 9
        - 7
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - 0
      - 2
      - 7
      - 0
  - calls:
    - args:
      - []
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value: []
  - calls:
    - args:
      - - '2025-01-30'
        - '2025-02-02'
        - '2025-02-03'
      - - 8
        - 1
        - 7
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - 0
      - 8
      - 1
pool: practice
family: d3-rolling-days
revision: 1
~~~

~~~ml
kind: task
id: d3-rolling-stores
skill: point_in_time_features
type: code
difficulty: 2
prompt: Напиши с нуля функцию `store_history(rows)`. Используй pandas. Список содержит `[store, day, value]` — строковый код магазина, дату `YYYY-MM-DD` и целые продажи от 0 до 1000. Пара магазин–дата уникальна, строки перемешаны. Верни список строк `[store, day, total]` по возрастанию магазина и даты. Для каждой входной строки `total` — целая сумма этого магазина за две предыдущие календарные даты, без текущей. При отсутствии истории ставь 0.
explanation: Сначала отдели магазины. Две соседние строки могут отстоять друг от друга на неделю.
starter: |
  # Напишите решение здесь
solution: |-
  import pandas as pd
  def store_history(rows):
      out=[]
      for store,g in pd.DataFrame(rows,columns=['s','d','v']).groupby('s',sort=True):
          g=g.sort_values('d')
          s=pd.Series(g.v.tolist(),index=pd.to_datetime(g.d))
          sums=s.rolling('2D',closed='left').sum().fillna(0)
          out.extend([store,d,int(v)] for d,v in zip(g.d,sums))
      return out
check:
  kind: calls
  function: store_history
  cases:
  - calls:
    - args:
      - - - B
          - '2025-01-03'
          - 2
        - - A
          - '2025-01-03'
          - 8
        - - A
          - '2025-01-01'
          - 6
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - A
        - '2025-01-01'
        - 0
      - - A
        - '2025-01-03'
        - 6
      - - B
        - '2025-01-03'
        - 0
  - calls:
    - args:
      - - - X
          - '2025-04-01'
          - 4
        - - X
          - '2025-04-04'
          - 7
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - X
        - '2025-04-01'
        - 0
      - - X
        - '2025-04-04'
        - 0
  - calls:
    - args:
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value: []
pool: practice
family: d3-rolling-stores
revision: 1
~~~

#### 2.3. Разметка и защита от утечек

#### 2.3.1. Горизонт и правое цензурирование

##### Положительный исход

Метка — ответ, который должна предсказать модель. Горизонт H — длина будущего интервала. Для бинарной метки достаточно одного подтверждённого события в (t0, t0+H].

```sql
SELECT hit FROM followup_events WHERE hit>40 AND hit<=47;
```

| Вход | Результат |
|---|---|
| События в 40, 42, 47, 48 | Подходят 42 и 47 |

##### Когда можно поставить ноль

Правое цензурирование означает, что к концу наблюдения событие ещё не зарегистрировано, а дальнейшая судьба объекта неизвестна. Если наблюдение закончилось раньше горизонта без исхода, метка неизвестна. Зрелой назовём строку, для которой наблюдение покрывает весь горизонт.

```sql
SELECT CASE WHEN observed_until>=t0+7 THEN 1 ELSE 0 END AS mature FROM followup;
```

| Вход | Результат |
|---|---|
| t0 = 5, наблюдение до 11 | Зрелость 0 независимо от исхода |

~~~ml
kind: image
id: d3-fig-4
src: assets/day-03/censoring.svg
alt: Исход в интервале (0, 30]. Время отсчитано от прогноза. У A и B одинаковая длина наблюдения, но у B исход уже зарегистрирован.
caption: Время отсчитано от прогноза. У A и B одинаковая длина наблюдения, но у B исход уже зарегистрирован.
~~~

~~~ml
kind: task
id: d3-t2-censoring-multi
revision: 2
skill: point_in_time_features
type: multi
difficulty: 2
prompt: |-
  Прогноз сделан в день `t0 = 40`, целевой исход ищется в полуинтервале `(40, 70]`. Наблюдение за пациентом непрерывно от дня `40` до даты выбытия включительно. Какие выводы о бинарной метке достоверны?
   Метка равна 1 при наличии события в окне и 0 при подтверждённом отсутствии. Выбери все верные выводы.
options:
- id: '0'
  text: Событий нет до дня `58`, затем пациент выбыл. Метка равна `0`.
- id: '1'
  text: Событие зафиксировано в день `70` при наблюдении до дня `70`. Метка равна `1`.
- id: '2'
  text: Событие зафиксировано в день `55`, после дня `56` наблюдения нет. Метка равна `1`.
- id: '3'
  text: Единственное событие было в день `40`, наблюдение полное до дня `70`. Метка равна `0`.
- id: '4'
  text: Событий не было до дня `69` включительно, далее наблюдения нет. Этого хватает для `0`.
correct:
- '1'
- '2'
- '3'
explanation: Для достоверного нуля необходимо наблюдение до дня 70 включительно. Исход в день 70 входит в (40, 70], исход в день 40 исключён. Подтверждённый исход в день 55 даёт 1 даже при последующем выбывании.
pool: practice
family: d3-t2-censoring-multi
~~~

~~~ml
kind: task
id: d3-t2-censor-predict
revision: 2
skill: point_in_time_features
type: predict
difficulty: 2
prompt: |-
  Предскажи результат. Для четырёх пациентов сделан прогноз в день `t0 = 100`, целевая переменная ищет исход в окне `(t0, t0 + H]` (для достоверного нуля нужно непрерывное наблюдение до `t0 + H` включительно без события в окне):

  - `A`: `observed_until = 120`, `hit = NULL`
  - `B`: `observed_until = 120`, `hit = 118`
  - `C`: `observed_until = 130`, `hit = NULL`
  - `D`: `observed_until = 130`, `hit = 130`

  `hit` — первое событие после прогноза или NULL при отсутствии события за время наблюдения. Аналитик пересчитал таргет с горизонтом `H = 19` дней (окно `(100, 119]`). Сколько теперь достоверных нулей? Введи одно целое число.
expected: '3'
explanation: 'Окно (100, 119]: у A, C и D наблюдение покрывает день 119 без события в окне (у D исход на 130-й день лежит за пределами окна). У B исход был на 118-й день (метка 1). Итого 3 достоверных нуля.'
pool: practice
family: d3-t2-censor-predict
~~~

~~~ml
kind: task
id: d3-label-observed
skill: point_in_time_features
type: code
difficulty: 2
prompt: В стартовом коде допущена ошибка. Исправь функцию `labels(rows, h)`. Строки списка имеют вид `[t0, end, hit]`. Время в целых сутках, наблюдение непрерывно от `t0` до `end` включительно. `hit` — первое событие строго после прогноза в пределах наблюдения или `None`. Для положительного целого горизонта `h` верни список меток в исходном порядке. Событие в `(t0,t0+h]` даёт 1, полное окно без события даёт 0, иначе `None`.
explanation: Досрочное событие уже устанавливает единицу. Для нуля нужно дождаться правой границы.
starter: |-
  def labels(rows,h):
      return [1 if x is not None and x<=t+h else 0 for t,end,x in rows]
solution: |-
  def labels(rows,h):
      return [1 if x is not None and x<=t+h else 0 if end>=t+h else None for t,end,x in rows]
check:
  kind: calls
  function: labels
  cases:
  - calls:
    - args:
      - - - 1
          - 3
          - 2
        - - 1
          - 3
          - null
        - - 1
          - 6
          - 6
        - - 1
          - 6
          - null
      - 5
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - 1
      - null
      - 1
      - 0
  - calls:
    - args:
      - - - 2
          - 8
          - 8
        - - 2
          - 2
          - null
      - 3
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - 0
      - null
  - calls:
    - args:
      - []
      - 7
      save: res
    assertions:
    - op: eq
      left: res
      value: []
pool: practice
family: d3-label-observed
revision: 1
~~~

~~~ml
kind: task
id: d3-t2-censor-sql
family: d3-t2-censor-sql
revision: 1
skill: point_in_time_features
type: project
pool: practice
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Дана таблица `followup(prediction_id, t0, observed_until, first_hit_day)`.
  Горизонт целевой переменной — 30 дней, полуинтервал `(t0, t0 + 30]`.

  Для каждой строки вычисли:
  - `y30`:
    - `1`, если `first_hit_day > t0` и `first_hit_day <= t0 + 30` и `first_hit_day <= observed_until`;
    - иначе `0`, если `observed_until >= t0 + 30`;
    - иначе `NULL` (правое цензурирование).
  - `is_mature`: `1`, если `observed_until >= t0 + 30`, иначе `0`.

  Выведи столбцы `prediction_id`, `y30`, `is_mature` и отсортируй по `prediction_id` по возрастанию.

  Время в целых сутках. В строке возможен один исход. Его дата first_hit_day может отсутствовать или лежать вне наблюдения. Наблюдение непрерывно от t0 до observed_until включительно.
explanation: |-
  Условие `first_hit_day <= observed_until` защищает от ситуации, когда в таблицу попала отметка за пределами достоверного окна наблюдения. `first_hit_day = t0` не входит в `(t0, t0 + 30]`, поэтому при полном наблюдении даёт `0`.

  ```sql
  SELECT prediction_id,
         CASE
           WHEN first_hit_day > t0
            AND first_hit_day <= t0 + 30
            AND first_hit_day <= observed_until THEN 1
           WHEN observed_until >= t0 + 30 THEN 0
           ELSE NULL
         END AS y30,
         CASE
           WHEN observed_until >= t0 + 30 THEN 1
           ELSE 0
         END AS is_mature
  FROM followup
  ORDER BY prediction_id;
  ```
project_path: projects/day-03/d3-t2-censor-sql/project.yaml
~~~

#### 2.3.2. Временное разбиение и аудит

##### Граница обучения

Train — строки обучения, test — отложенные для оценки. Когорта — группа, отобранная по общему правилу. Для зрелой когорты оставляем полные горизонты даже при ранней единице. Это отдельное решение о составе выборки. Оно может изменить долю исходов, если выбытие связано с риском.

```sql
SELECT prediction_id FROM followup WHERE observed_until>=t0+7 AND t0+7<50;
```

| Вход | Результат |
|---|---|
| Тест с 50, горизонт 7 | Последний прогноз обучения в 42 |

##### Параметры преобразования

Параметры заполнения пропусков оценивают только на обучении. Применение того же среднего к тесту имитирует работу с будущими данными.

```python
mu = train.mean()
x = train.fillna(mu)
y = test.fillna(mu)
```

| Вход | Результат |
|---|---|
| Обучение 2, 6. В тесте пропуск | Подставляем 4 |

##### Масштабирование

Стандартизация вычитает среднее и делит на стандартное отклонение. `std(ddof=0)` считает его с делителем, равным числу наблюдений. Среднее и разброс берём по заполненному обучению. При постоянном столбце можно принять делитель равным единице.

```python
scale = x.std(ddof=0) or 1.0
z = (y - x.mean()) / scale
```

| Вход | Результат |
|---|---|
| Обучение 2, 6. Тест 8 | Среднее 4, разброс 2, результат 2 |

~~~ml
kind: task
id: d3-cutoff
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  Тест начинается в сутки 80. Обучение использует события до конца суток 79. Метка известна только в конце горизонта 14 суток после прогноза. Наблюдение полное. Каков последний допустимый момент прогноза в обучении?

  Выбери один вариант.
explanation: У прогноза 65 горизонт заканчивается в 79. Прогноз 66 требует данных из теста.
options:
- id: '0'
  text: '65'
- id: '1'
  text: '66'
- id: '2'
  text: '79'
correct:
- '0'
pool: practice
family: d3-cutoff
revision: 1
~~~

~~~ml
kind: task
id: d3-impute-train
skill: point_in_time_features
type: single
difficulty: 2
prompt: |-
  В обучении цены 10, 30 и пропуск. В тесте 80 и пропуск. Какую пару значений подставить в пропуски обучения и теста при заполнении средним без утечки?

  Выбери один вариант.
explanation: Параметр заполнения равен (10+30)/2. Тестовые цены не участвуют в оценке параметра.
options:
- id: '0'
  text: 20 и 80
- id: '1'
  text: 40 и 40
- id: '2'
  text: 20 и 20
correct:
- '2'
pool: practice
family: d3-impute-train
revision: 1
~~~

~~~ml
kind: task
id: d3-mature-split
skill: point_in_time_features
type: code
difficulty: 2
prompt: Напиши с нуля функцию `split(rows, cutoff, h)`. Список содержит строки `[id,t0,end]` из целых чисел, `id` уникален, наблюдение непрерывно до `end` включительно. В обоих наборах оставь только полные горизонты `end >= t0+h`, где `h>0` — целое число суток. Метка обучающей строки должна стать известна строго до целого `cutoff`, то есть `t0+h < cutoff`. В тесте прогнозы начинаются с `cutoff` включительно. Промежуточные строки отбрось. Верни `[train_ids,test_ids]`, сохраняя исходный порядок внутри списков.
explanation: Когда метка закрывается ровно в начале теста, для обучения она опоздала.
starter: |
  # Напишите решение здесь
solution: |-
  def split(rows,cutoff,h):
      a,b=[],[]
      for i,t,end in rows:
          if end<t+h: continue
          if t+h<cutoff: a.append(i)
          elif t>=cutoff: b.append(i)
      return [a,b]
check:
  kind: calls
  function: split
  cases:
  - calls:
    - args:
      - - - 8
          - 69
          - 99
        - - 2
          - 70
          - 100
        - - 5
          - 100
          - 130
        - - 1
          - 99
          - 150
        - - 6
          - 110
          - 139
        - - 3
          - 40
          - 90
      - 100
      - 30
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 8
        - 3
      - - 5
  - calls:
    - args:
      - []
      - 10
      - 1
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - []
      - []
  - calls:
    - args:
      - - - 1
          - 1
          - 2
        - - 3
          - 10
          - 12
        - - 2
          - 8
          - 12
      - 10
      - 2
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - []
      - - 3
pool: practice
family: d3-mature-split
revision: 1
~~~

~~~ml
kind: task
id: d3-t2-leak-review
revision: 2
skill: point_in_time_features
type: review
difficulty: 3
prompt: |-
  Для каждого прогноза нужна последняя по времени события доступная цена за 30 дней строго до `t0`. В `prices(sku, event_time, available_time, price)` по товару уникальны `event_time`. В `p(pid, sku, t0, hit, observed_until)` `pid` уникален, `hit` — первое зарегистрированное событие начиная с `t0` или пропуск (возможен только один исход), `observed_until` — последний полностью наблюдаемый день. Прогнозы теста начинаются в день `100`. Обучение использует данные, закрытые к концу дня `99`. Для оценки выбрана зрелая когорта с полным наблюдением.

  Найди ошибки в построении признака, целевой переменной, временном разбиении и масштабировании. Предложи исправления и приведи один контрпример, на котором простой фильтр `available_time <= t0` после `merge_asof` теряет доступную цену.

  Все времена — целые сутки. Для каждого pid сохрани цену с максимальным event_time в [t0−30,t0) при available_time <= t0 или пропуск. Метка равна 1 при исходе в (t0,t0+30], иначе 0 для полностью наблюдавшихся. В обучении есть известные разные цены. Ответ дай текстом по четырём этапам с числовым примером. При неполном наблюдении без исхода укажи, известна ли метка.
  Входные таблицы — DataFrame pandas. Пропуски цены заполняются средним перед стандартизацией.
starter: |
  import pandas as pd


  def prepare(p, prices):
      df = pd.merge_asof(
          p.sort_values("t0"), prices.sort_values("event_time"),
          left_on="t0", right_on="event_time", by="sku",
          direction="nearest"
      )
      df["y"] = (df["hit"].notna() & (df["hit"] <= df["t0"] + 30)).astype(int)
      x = df.price.fillna(df.price.mean())
      df["z"] = (x - x.mean()) / x.std(ddof=0)
      return df[df.t0 < 100], df[df.t0 >= 100]
rubric:
- id: past
  points: 25
  full: Для каждого pid и sku ограничивает event_time диапазоном [t0−30,t0), исключает будущие и точные совпадения и выбирает максимальный допустимый event_time.
  half: Замечает риск nearest, но пропускает границу окна или точное совпадение.
  critical: true
- id: ready
  points: 25
  full: Проверяет available_time <= t0 до выбора строки, приводит контрпример с запоздавшей ценой и старой доступной, сохраняет pid без истории.
  half: Упоминает задержку без корректного порядка фильтрации и выбора.
  critical: true
- id: target
  points: 20
  full: Описывает окно (t0,t0+30], пропуск незрелого исхода и правило полного наблюдения для выбранной когорты.
  half: Замечает ложные нули, но не задаёт правило зрелости.
  critical: true
- id: cutoff
  points: 15
  full: Оставляет в обучении только прогнозы с t0+30 <= 99 и полным наблюдением, тест начинает с t0 >= 100 и проверяет зрелость отдельно.
  half: Разделяет по времени, но пропускает пересечение горизонта обучения с тестом.
  critical: true
- id: fit
  points: 15
  full: Обучает параметры заполнения пропусков и масштабирования только на train, на test применяет сохранённые преобразования.
  half: Обнаруживает общий fit, но не указывает порядок исправления.
  critical: true
reference: |-
  Для каждого pid ограничиваю строки того же sku по t0−30 <= event_time < t0 и available_time <= t0, затем выбираю самую позднюю. Сохраняю pid без истории с пропуском. Контрпример: при t0 = 10 цена дня 9 доступна с 11, цена дня 8 доступна с 8. Удалив позднюю запись после выбора дня 9, потеряю цену дня 8.
  Учитываю события только до observed_until включительно. Событие ищу в (t0, t0+30]. Неполное наблюдение без события не даёт нуля. Для зрелой когорты требую observed_until >= t0+30. В обучении дополнительно t0+30 <= 99, то есть t0 <= 69. Тест начинается со 100 и требует своего закрытого горизонта. Пропуски заполняю средним обучения. Вычисляю среднее и стандартное отклонение заполненного train и переношу их на test. При нулевом разбросе беру делитель 1.
explanation: Ограничь кандидатов для каждого pid до выбора цены, проверь давность, готовность и строгое прошлое. Зафиксируй зрелую когорту, календарную границу обучения (t0 + 30 <= 99) и обучай препроцессинг только на train.
pool: practice
family: d3-t2-leak-review
rubric_revision: 2
~~~

**Источники и задачи.** [Feast — исторический срез](https://docs.feast.dev/getting-started/concepts/point-in-time-joins), pandas — [группировка](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.DataFrame.groupby.html), [merge_asof](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html), [rolling](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html). [Неполные наблюдения](https://scikit-survival.readthedocs.io/en/stable/user_guide/understanding_predictions.html), [утечки при подготовке данных](https://scikit-learn.org/stable/common_pitfalls.html). Вопросы о разделении выборки и утечках опираются на [открытый банк вопросов по ML](https://github.com/Shubhamparihar210/Interview_questions_gfg/blob/main/Machine%20Learning.md).

## Закрепление

### Итоговый тест

~~~ml
kind: task
id: d3-final-sql-window
family: d3-final-sql-window
pool: practice
skill: sql_analytics
type: single
difficulty: 2
prompt: |-
  Дана таблица `orders`:

  | order_id | client_id | amount_kopecks | status |
  |---:|---:|---:|---|
  | 10 | 1 | 100 | paid |
  | 11 | 1 | 100 | paid |
  | 12 | 1 | 100 | paid |
  | 20 | 2 | 100 | paid |
  | 21 | 2 | 100 | paid |
  | 22 | 2 | 90 | paid |
  | 30 | 3 | 10 | paid |
  | 31 | 3 | 5 | canceled |

  Выполняется запрос:

  ```sql
  WITH ranked AS (
    SELECT order_id,
           client_id,
           amount_kopecks,
           DENSE_RANK() OVER (
             PARTITION BY client_id
             ORDER BY amount_kopecks DESC
           ) AS rnk
    FROM orders
    WHERE status = 'paid'
  )
  SELECT client_id,
         SUM(amount_kopecks) AS top2_sum,
         COUNT(*) AS n_top2
  FROM ranked
  WHERE rnk <= 2
  GROUP BY client_id
  ORDER BY client_id;
  ```

  Какие строки вернёт этот запрос?

  Выбери один вариант.
options:
- id: '0'
  text: 'Три строки: (1, 200, 2), (2, 200, 2), (3, 10, 1).'
- id: '1'
  text: 'Три строки: (1, 300, 3), (2, 200, 2), (3, 10, 1).'
- id: '2'
  text: 'Три строки: (1, 300, 3), (2, 290, 3), (3, 15, 2).'
- id: '3'
  text: 'Три строки: (1, 300, 3), (2, 290, 3), (3, 10, 1).'
correct:
- '3'
explanation: '`DENSE_RANK()` присваивает одинаковый ранг равным суммам и не пропускает следующий ранг. У клиента 1 три заказа по 100 получают ранг 1 и все входят в `rnk <= 2`; у клиента 2 суммы 100, 100, 90 получают ранги 1, 1, 2; у клиента 3 один оплаченный заказ на 10. Поэтому результат: (1, 300, 3), (2, 290, 3), (3, 10, 1).'
revision: 2
~~~

~~~ml
kind: task
id: d3-final-pit-multi
family: d3-final-pit-multi
pool: practice
skill: point_in_time_features
type: multi
difficulty: 2
prompt: |-
  Есть события и признаки. Для каждого события выбирается признак той же сущности с максимальным `feature_time` среди строк, у которых одновременно выполнены условия `feature_time <= event_time` и `available_time <= event_time`. При равном времени признака предпочитай более позднюю доступную публикацию. Если подходящего признака нет, значение считается `NULL`.

  События:

  | entity_id | event_time |
  |---|---:|
  | A | 10 |
  | A | 20 |
  | B | 5 |

  Признаки:

  | entity_id | feature_time | available_time | value |
  |---|---:|---:|---:|
  | A | 9 | 9 | 100 |
  | A | 9 | 12 | 200 |
  | A | 15 | 15 | 300 |
  | A | 20 | 20 | 400 |

  Какие утверждения верны?

  Выбери все верные варианты.
options:
- id: '0'
  text: Для события A с `event_time = 10` выбрано значение 100.
- id: '1'
  text: Для события A с `event_time = 10` выбрано значение 200.
- id: '2'
  text: Для события A с `event_time = 20` выбрано значение 400.
- id: '3'
  text: Для события B с `event_time = 5` значение равно `NULL`.
correct:
- '0'
- '2'
- '3'
explanation: Для A при `event_time = 10` строка со значением 200 не проходит по `available_time = 12 > 10`, поэтому выбирается 100. При `event_time = 20` доступна строка с `feature_time = 20` и `available_time = 20`, она и выбирается. Для B подходящих признаков нет, поэтому значение `NULL`.
revision: 2
~~~

### Итоговая задача

~~~ml
kind: task
id: d3-final-pit-pipeline
family: d3-final-pit-pipeline
pool: practice
skill: point_in_time_features
type: code
difficulty: 3
prompt: |-
  Напиши с нуля функцию `build_pit_dataset(events, features, load_batches)`.

  Вход:
  - `events` — список строк (списков или кортежей) `(event_id, entity_id, event_time, label)`, где `event_id` и `entity_id` — строки, `event_time` — целое число, `label` — `0`, `1` или `None`;
  - `features` — список строк (списков или кортежей) `(entity_id, feature_time, available_time, value)`, где `entity_id` — строка, `feature_time` и `available_time` — целые числа, `value` — число;
  - `load_batches` — список пакетов (батчей); каждый батч — список строк (списков или кортежей) того же вида, что и `features`.

  Порядок работы:
  1. Объедини строки признаков в порядке поступления: сначала `features`, затем батчи `load_batches` по порядку и строки внутри батча по порядку. `pos` строки — её индекс в объединённом списке.
  2. Для каждого события возьми кандидатов той же `entity_id`, у которых одновременно `feature_time <= event_time` и `available_time <= event_time`. Нет кандидатов — пропусти событие. Иначе выбери ровно одного с максимальным ключом `(feature_time, available_time, pos)`.
  3. Оставленные события отсортируй по `(event_time, entity_id, event_id)`.
  4. Пусть `unique_times` — отсортированный список уникальных `event_time` оставленных событий. Если `len(unique_times) < 2` — все события идут в `test`, а `train = []`. Иначе `cutoff_idx = len(unique_times) // 2`: события с `event_time` из `unique_times[:cutoff_idx]` идут в `train`, остальные — в `test`.
  5. Верни словарь `{"train": [...], "test": [...]}`; каждый элемент — словарь с ключами `event_id`, `entity_id`, `event_time`, `feature_time`, `value`, `label`, где `value` — это `round(float(value), 4)`.

  Идентификаторы событий уникальны. Метку перенеси без изменений, включая `None`. Здесь собираем данные до обучения.
starter: |
  # Напишите решение здесь
solution: |
  def build_pit_dataset(events, features, load_batches):
      rows = list(features)
      for batch in load_batches:
          rows.extend(batch)

      kept = []
      for event_id, entity_id, event_time, label in events:
          candidates = [
              (feature_time, available_time, pos, value)
              for pos, (ent, feature_time, available_time, value) in enumerate(rows)
              if ent == entity_id and feature_time <= event_time and available_time <= event_time
          ]
          if not candidates:
              continue
          feature_time, _, _, value = max(candidates)
          kept.append((event_time, entity_id, event_id, feature_time, value, label))

      kept.sort(key=lambda row: row[:3])

      times = sorted({row[0] for row in kept})
      if len(times) < 2:
          train, test = [], kept
      else:
          cutoff = times[len(times) // 2]
          train = [row for row in kept if row[0] < cutoff]
          test = [row for row in kept if row[0] >= cutoff]

      def to_item(row):
          event_time, entity_id, event_id, feature_time, value, label = row
          return {
              "event_id": event_id,
              "entity_id": entity_id,
              "event_time": event_time,
              "feature_time": feature_time,
              "value": round(float(value), 4),
              "label": label,
          }

      return {"train": [to_item(r) for r in train], "test": [to_item(r) for r in test]}
check:
  kind: calls
  function: build_pit_dataset
  cases:
  - bindings:
      ev:
      - - e20
        - A
        - 20
        - 1
      - - e30
        - A
        - 30
        - 0
      feats:
      - - A
        - 20
        - 20
        - 400.0
      - - A
        - 20
        - 25
        - 999.0
      - - A
        - 15
        - 15
        - 300.0
      batches: []
    calls:
    - args:
      - ref: ev
      - ref: feats
      - ref: batches
      save: res
    assertions:
    - op: eq
      left: res
      value:
        train:
        - event_id: e20
          entity_id: A
          event_time: 20
          feature_time: 20
          value: 400.0
          label: 1
        test:
        - event_id: e30
          entity_id: A
          event_time: 30
          feature_time: 20
          value: 999.0
          label: 0
  - bindings:
      ev:
      - - e15
        - A
        - 15
        - 1
      feats:
      - - A
        - 10
        - 10
        - 100.0
      batches:
      - - - A
          - 10
          - 12
          - 150.0
    calls:
    - args:
      - ref: ev
      - ref: feats
      - ref: batches
      save: res
    assertions:
    - op: eq
      left: res
      value:
        train: []
        test:
        - event_id: e15
          entity_id: A
          event_time: 15
          feature_time: 10
          value: 150.0
          label: 1
  - bindings:
      ev:
      - - e3
        - B
        - 20
        - null
      feats:
      - - B
        - 25
        - 10
        - 777.0
      - - B
        - 10
        - 10
        - 50.0
      batches: []
    calls:
    - args:
      - ref: ev
      - ref: feats
      - ref: batches
      save: res
    assertions:
    - op: eq
      left: res
      value:
        train: []
        test:
        - event_id: e3
          entity_id: B
          event_time: 20
          feature_time: 10
          value: 50.0
          label: null
  - bindings:
      ev:
      - - '1'
        - B
        - 10
        - 0
      - - '3'
        - A
        - 10
        - 0
      - - '2'
        - A
        - 10
        - 1
      - - '4'
        - B
        - 20
        - 1
      feats:
      - - A
        - 9
        - 9
        - 1.0
      - - B
        - 9
        - 9
        - 2.0
      batches: []
    calls:
    - args:
      - ref: ev
      - ref: feats
      - ref: batches
      save: res
    assertions:
    - op: eq
      left: res
      value:
        train:
        - event_id: '2'
          entity_id: A
          event_time: 10
          feature_time: 9
          value: 1.0
          label: 1
        - event_id: '3'
          entity_id: A
          event_time: 10
          feature_time: 9
          value: 1.0
          label: 0
        - event_id: '1'
          entity_id: B
          event_time: 10
          feature_time: 9
          value: 2.0
          label: 0
        test:
        - event_id: '4'
          entity_id: B
          event_time: 20
          feature_time: 9
          value: 2.0
          label: 1
  - bindings:
      ev:
      - - e1
        - A
        - 10
        - 1
      - - e2
        - A
        - 10
        - 0
      feats:
      - - A
        - 9
        - 9
        - 0.333333
      batches: []
    calls:
    - args:
      - ref: ev
      - ref: feats
      - ref: batches
      save: res
    assertions:
    - op: eq
      left: res
      value:
        train: []
        test:
        - event_id: e1
          entity_id: A
          event_time: 10
          feature_time: 9
          value: 0.3333
          label: 1
        - event_id: e2
          entity_id: A
          event_time: 10
          feature_time: 9
          value: 0.3333
          label: 0
  - calls:
    - args:
      - []
      - []
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value:
        train: []
        test: []
explanation: 'Строки признаков склеиваются в порядке поступления и получают `pos`. Для события подходят только строки той же сущности с `feature_time <= event_time` и `available_time <= event_time`, побеждает максимум `(feature_time, available_time, pos)` — будущая ревизия не затирает уже доступную. Сплит идёт по уникальным `event_time`: все события одного времени попадают в один сплит, при единственном уникальном времени всё уходит в `test`.'
revision: 2
~~~

## Банк контроля

~~~ml
kind: task
id: d3-ctrl-sql-sql
family: d3-ctrl-sql-sql
revision: 2
skill: sql_analytics
type: project
pool: control
difficulty: 2
prompt: |-
  Напиши SQL-запрос с нуля.

  Даны таблицы `devices(device_id, model, owner_id)` и `readings(reading_id, device_id, measured_at, value)`.

  Для каждого устройства посчитай:
  - `n_readings` — число всех записей `readings` по этому устройству;
  - `n_known` — число записей с известным значением (`value IS NOT NULL`, значение `0` считается известным).

  Устройства без показаний должны участвовать в расчёте. Оставь только устройства, у которых `n_known < 2`.
  Выведи столбцы `device_id`, `model`, `n_readings`, `n_known` и отсортируй по `device_id` по возрастанию.
explanation: |-
  Используй `LEFT JOIN`, чтобы сохранить устройства без показаний, и фильтруй агрегат через `HAVING COUNT(r.value) < 2`.

  ```sql
  SELECT d.device_id, d.model,
         COUNT(r.reading_id) AS n_readings,
         COUNT(r.value) AS n_known
  FROM devices AS d
  LEFT JOIN readings AS r ON r.device_id = d.device_id
  GROUP BY d.device_id, d.model
  HAVING COUNT(r.value) < 2
  ORDER BY d.device_id;
  ```
project_path: projects/day-03/d3-ctrl-sql-sql/project.yaml
~~~

~~~ml
kind: task
id: d3-ctrl-pit-code
revision: 2
explanation: Для каждого события отбираются признаки той же сущности с feature_time <= event_time и берётся ровно один последний по времени (или None, если подходящих нет), что исключает утечку и размножение строк.
skill: point_in_time_features
type: code
pool: control
prompt: |-
  Напиши с нуля функцию `join_pit(events, features)`.

  Вход:
  - `events` — список словарей `{"id": int, "entity_id": str, "time": int}`;
  - `features` — список словарей `{"entity_id": str, "feature_time": int}`.

  Верни список пар `[event_id, feature_time]` для всех событий. В каждой паре event_id равен id события, а feature_time — времени последнего признака той же `entity_id` с `feature_time <= time`. Если подходящего признака нет, верни `[event_id, None]`. Строки событий не размножай, порядок событий сохрани.
difficulty: 2
starter: |
  # Напишите решение здесь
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
      - - id: 1
          entity_id: A
          time: 10
      - - entity_id: A
          feature_time: 5
        - entity_id: A
          feature_time: 15
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 1
        - 5
  - calls:
    - args:
      - - id: 2
          entity_id: B
          time: 3
      - - entity_id: B
          feature_time: 5
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 2
        - null
  - calls:
    - args:
      - []
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value: []
  - calls:
    - args:
      - - id: 9
          entity_id: A
          time: 2
      - []
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 9
        - null
  - calls:
    - args:
      - - id: 8
          entity_id: X
          time: 5
        - id: 2
          entity_id: X
          time: 3
        - id: 4
          entity_id: Y
          time: 2
      - - entity_id: X
          feature_time: 5
        - entity_id: X
          feature_time: 1
        - entity_id: X
          feature_time: 4
        - entity_id: X
          feature_time: 1
      save: res
    assertions:
    - op: eq
      left: res
      value:
      - - 8
        - 5
      - - 2
        - 1
      - - 4
        - null
family: d3-ctrl-pit-code
~~~

~~~ml
kind: task
id: d3-ctrl-pit-review
revision: 2
explanation: Обычный merge по entity без временного условия подтягивает будущие признаки и при нескольких записях на сущность размножает строки; нужен PIT-join с выбором последнего признака при feature_time <= event_time.
skill: point_in_time_features
type: review
pool: control
prompt: |-
  Проведи ревью функции `join_features(events, features)`. В `events` есть столбцы `event_id`, `entity_id`, `event_time`; у `features` — `entity_id`, `feature_time`, `value` (у одной сущности может быть несколько записей признаков во времени).

  Найди утечку будущих признаков и проблему размножения строк, предложи корректное исправление.

  Даны два DataFrame pandas. Времена целые, event_id и пара (entity_id, feature_time) уникальны в своих таблицах. Признак доступен сразу. Нужна одна строка на событие с последним value при feature_time <= event_time или пропуском. Ответ — два дефекта и алгоритм исправления текстом.
starter: |
  def join_features(events, features):
      return events.merge(features, on="entity_id", how="left")
rubric:
- id: leak
  points: 40
  full: Указано, что merge без временного ограничения использует будущие признаки; нужно feature_time <= event_time.
  half: Упомянута утечка, но не сформулировано временное ограничение.
  critical: true
- id: multiplication
  points: 30
  full: Указано, что many-to-many merge размножает строки события; нужно выбирать последний доступный признак или dedup.
  half: Упомянуто размножение строк без объяснения причины.
- id: fix
  points: 30
  full: Предложен корректный PIT-join с latest feature_time <= event_time и сохранением одной строки на событие.
  half: Предложено частичное исправление без явного latest/dedup.
difficulty: 3
reference: Соединение по сущности создаёт все пары, включая будущие записи. Сортирую обе таблицы по их временным ключам глобально и применяю merge_asof с by="entity_id", left_on="event_time", right_on="feature_time", direction="backward", allow_exact_matches=True. Сохраняются и события без истории.
family: d3-ctrl-pit-review
rubric_revision: 2
~~~
