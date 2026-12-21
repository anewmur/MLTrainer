---
id: python-01
order: 1
title: День 1 · Python и диагностика ML
skills: [py_internals, py_structures, numpy_pandas_core, sklearn_pipelines]
livecoding_default: 5
planned_minutes: 360
---
# Занятие 1. Python и диагностика ML

Глава 1 курса: внутренности Python, структуры данных, NumPy, Pandas и sklearn — ровно те места, где на интервью ловят ошибки и где в проде появляются утечки данных.

## Livecoding

Разминка: задачи из общего банка алгоритмов. Решайте без подсказок, вслух проговаривая сложность по времени и памяти.

## Повторение и контроль

Это первый день, поэтому повторять пока нечего: со второго дня здесь появятся вопросы по навыкам прошлых занятий.

## Основной блок

### Тема 1.1. Внутренности Python: аргументы по умолчанию, контекстные менеджеры, копии, GIL

**Аргументы по умолчанию.** Значение по умолчанию вычисляется один раз — при выполнении `def`. Изменяемый объект (`[]`, `{}`) становится общим для всех вызовов. Правильный шаблон — `default=None` и создание объекта внутри функции.

```python
def add_item(item, bucket=None):
    if bucket is None:
        bucket = []
    bucket.append(item)
    return bucket
```

**Контекстные менеджеры.** `with` вызывает `__enter__`, а затем `__exit__(exc_type, exc, tb)` — даже если внутри было исключение. Если `__exit__` вернёт истину, исключение подавляется. В `@contextmanager` освобождение ресурса нужно ставить в `try … finally` вокруг `yield`, иначе при исключении код после `yield` не выполнится.

**Поверхностная и глубокая копия.** `copy.copy`, `list(x)`, `x[:]` копируют только внешний контейнер — вложенные объекты общие. `copy.deepcopy` рекурсивно копирует всё. Классическая ловушка — `[[0] * m] * n`: n ссылок на одну строку.

**GIL.** В CPython одновременно байткод исполняет один поток. Но NumPy и PyTorch отпускают GIL внутри тяжёлых C/CUDA-операций, поэтому потоки там реально ускоряют вычисления, а чистый Python-цикл в потоках — нет (для CPU-bound нужен multiprocessing). Для I/O-bound задач потоки работают хорошо: GIL отпускается на ожидании.

#### Тест 1.1

~~~ml
kind: task
id: d1-defaults-when
skill: py_internals
type: single
prompt: Когда создаётся список bucket в def add_item(item, bucket=[])?
options:
- {id: '0', text: При каждом вызове функции}
- {id: '1', text: Один раз при выполнении def}
- {id: '2', text: При первом вызове без bucket}
correct: ['1']
explanation: Значения по умолчанию вычисляются один раз при выполнении определения функции и затем переиспользуются.
~~~

~~~ml
kind: task
id: d1-defaults-predict
skill: py_internals
type: predict
prompt: |
  def add_item(item, bucket=[]):
      bucket.append(item)
      return bucket

  add_item(1)
  add_item(2, [])
  print(add_item(3))
expected: '[1, 3]'
explanation: Вызовы без bucket работают с общим списком, а вызов с [] получил отдельный список.
~~~

~~~ml
kind: task
id: d1-resources-multi
skill: py_internals
type: multi
prompt: Что верно про контекстные менеджеры?
options:
- {id: '0', text: __exit__ вызывается и при исключении внутри with}
- {id: '1', text: Если __exit__ вернул True, исключение подавляется}
- {id: '2', text: В @contextmanager код после yield выполнится при исключении и без try/finally}
- {id: '3', text: with open(...) закрывает файл даже при ошибке чтения}
correct: ['0', '1', '3']
explanation: Без try/finally вокруг yield исключение выбрасывается в генератор в точке yield, и код после него не выполняется.
~~~

~~~ml
kind: task
id: d1-copy-predict
skill: py_internals
type: predict
prompt: |
  import copy
  cfg = {"layers": [64, 32]}
  shallow = copy.copy(cfg)
  deep = copy.deepcopy(cfg)
  shallow["layers"].append(16)
  print(len(cfg["layers"]), len(deep["layers"]))
expected: '3 2'
explanation: Поверхностная копия делит вложенный список с оригиналом, глубокая — нет.
~~~

~~~ml
kind: task
id: d1-gil-single
skill: py_internals
type: single
prompt: Почему 4 потока ускоряют умножение больших матриц NumPy, но не ускоряют чистый Python-цикл с арифметикой?
options:
- {id: '0', text: NumPy отключает GIL во всём процессе}
- {id: '1', text: NumPy отпускает GIL внутри C-кода, а байткод Python исполняется под GIL по одному потоку}
- {id: '2', text: Python-циклы всегда исполняются в одном потоке ОС}
correct: ['1']
explanation: Тяжёлые C/BLAS-операции выполняются без GIL; байткод Python — только под ним.
~~~

#### Задача 1.1. Исправить add_item

~~~ml
kind: task
id: d1-add-item
skill: py_internals
type: code
difficulty: 1
prompt: |
  Функция add_item(item, bucket) добавляет item в bucket и возвращает его. Если bucket не передан, нужно создать новый список при каждом вызове. Переданный список изменяется на месте.
starter: |
  def add_item(item, bucket=[]):
      bucket.append(item)
      return bucket
solution: |
  def add_item(item, bucket=None):
      if bucket is None:
          bucket = []
      bucket.append(item)
      return bucket
hints:
- Используйте None как маркер «аргумент не передан».
explanation: Изменяемый объект по умолчанию общий для всех вызовов; создавайте его внутри функции.
check:
  kind: calls
  function: add_item
  cases:
  - calls:
    - {args: [1], save: a}
    - {args: [2], save: b}
    assertions:
    - {op: eq, left: b, value: [2]}
    - {op: is_not, left: a, right: b}
  - calls:
    - {args: [3, [1]], save: v}
    assertions:
    - {op: eq, left: v, value: [1, 3]}
  - calls:
    - {args: [0, null], save: v}
    assertions:
    - {op: eq, left: v, value: [0]}
~~~

#### Задача 1.2. Контекстный менеджер с гарантированной очисткой

~~~ml
kind: task
id: d1-ctx-finally
skill: py_internals
type: code
difficulty: 2
prompt: |
  Допишите контекстный менеджер track(log): при входе он добавляет в log строку "open", при выходе — "close", причём "close" должен появиться и тогда, когда внутри with возникло исключение. Исключение не подавляется. Функцию run(fail) менять не нужно: она возвращает log.
starter: |
  from contextlib import contextmanager

  @contextmanager
  def track(log):
      log.append("open")
      yield log
      log.append("close")

  def run(fail):
      log = []
      try:
          with track(log):
              log.append("work")
              if fail:
                  raise ValueError("bad batch")
      except ValueError:
          log.append("caught")
      return log
solution: |
  from contextlib import contextmanager

  @contextmanager
  def track(log):
      log.append("open")
      try:
          yield log
      finally:
          log.append("close")

  def run(fail):
      log = []
      try:
          with track(log):
              log.append("work")
              if fail:
                  raise ValueError("bad batch")
      except ValueError:
          log.append("caught")
      return log
hints:
- Исключение из тела with «прилетает» в генератор в точке yield.
explanation: Без try/finally вокруг yield код очистки при исключении не выполняется.
check:
  kind: calls
  function: run
  cases:
  - calls:
    - {args: [false], save: v}
    assertions:
    - {op: eq, left: v, value: [open, work, close]}
  - calls:
    - {args: [true], save: v}
    assertions:
    - {op: eq, left: v, value: [open, work, close, caught]}
~~~

#### Задача 1.3. Независимые строки сетки

~~~ml
kind: task
id: d1-grid
skill: py_internals
type: code
difficulty: 1
prompt: |
  make_grid(n, m, i, j, value) создаёт сетку n×m из нулей, записывает value в клетку (i, j) и возвращает сетку. Сейчас запись «размножается» по всем строкам — исправьте.
starter: |
  def make_grid(n, m, i, j, value):
      grid = [[0] * m] * n
      grid[i][j] = value
      return grid
solution: |
  def make_grid(n, m, i, j, value):
      grid = [[0] * m for _ in range(n)]
      grid[i][j] = value
      return grid
explanation: "[[0] * m] * n — это n ссылок на один список; генератор списка создаёт n независимых строк."
check:
  kind: calls
  function: make_grid
  cases:
  - calls:
    - {args: [2, 2, 0, 1, 5], save: v}
    assertions:
    - {op: eq, left: v, value: [[0, 5], [0, 0]]}
  - calls:
    - {args: [3, 1, 2, 0, 7], save: v}
    assertions:
    - {op: eq, left: v, value: [[0], [0], [7]]}
~~~

#### Задача 1.4. Устно: GIL в DataLoader и инференсе

~~~ml
kind: task
id: d1-gil-written
skill: py_internals
type: written
difficulty: 2
prompt: Объясните, что такое GIL и почему в PyTorch DataLoader используют num_workers (процессы), а инференс модели на GPU из нескольких потоков всё же может давать выигрыш.
rubric:
- {id: def, points: 30, full: "GIL — блокировка CPython: байткод одновременно исполняет только один поток"}
- {id: release, points: 35, full: "C/CUDA-операции NumPy и PyTorch отпускают GIL, поэтому потоки параллелятся на тяжёлых операциях и на I/O"}
- {id: workers, points: 35, full: "Предобработка в DataLoader — CPU-bound Python-код, поэтому нужны отдельные процессы (num_workers), а не потоки"}
explanation: Ключ — различать CPU-bound Python-код и код, который выполняется вне GIL.
~~~

### Тема 1.2. Структуры данных: хеширование и сложность поиска

**Хешируемость.** Ключом словаря и элементом множества может быть только хешируемый объект: неизменяемый, с `__hash__` и согласованным `__eq__`. `list`, `dict`, `set` — нехешируемы. Кортеж хешируем, только если хешируемы все его элементы: `hash((1, [2]))` даёт `TypeError: unhashable type: 'list'`. Вложенную структуру можно «заморозить»: списки → кортежи, словари → `tuple(sorted(d.items()))` или `frozenset`.

**Сложность.** `x in list` — O(n) перебором; `x in set` и `key in dict` — O(1) в среднем (хеш-таблица), O(n) в худшем при коллизиях. Проверка m элементов по списку из n — O(n·m); переход на множество — O(n + m).

#### Тест 1.2

~~~ml
kind: task
id: d1-hash-multi
skill: py_structures
type: multi
prompt: Какие объекты можно использовать как ключ словаря?
options:
- {id: '0', text: "(1, 2, 'a')"}
- {id: '1', text: "(1, [2, 3])"}
- {id: '2', text: "frozenset({1, 2})"}
- {id: '3', text: "{'lr': 0.1}"}
correct: ['0', '2']
explanation: Кортеж со списком внутри нехешируем; dict нехешируем; frozenset и кортеж неизменяемых — хешируемы.
~~~

~~~ml
kind: task
id: d1-lookup-single
skill: py_structures
type: single
prompt: Есть список из 10^6 id пользователей и 10^5 запросов «есть ли id в списке». Какая сложность у решения с set(ids)?
options:
- {id: '0', text: "O(n·m)"}
- {id: '1', text: "O(n + m) в среднем"}
- {id: '2', text: "O(m log n)"}
correct: ['1']
explanation: Построение множества — O(n), каждая проверка — O(1) в среднем.
~~~

#### Задача 2.1. Уникальные конфигурации экспериментов

~~~ml
kind: task
id: d1-unique-configs
skill: py_structures
type: code
difficulty: 2
prompt: |
  count_unique(configs) получает список словарей гиперпараметров; значения — числа, строки или списки чисел. Верните число различных конфигураций (порядок ключей не важен). Сейчас код падает с TypeError: unhashable type.
starter: |
  def count_unique(configs):
      return len(set(tuple(c.items()) for c in configs))
solution: |
  def count_unique(configs):
      def freeze(value):
          if isinstance(value, list):
              return tuple(freeze(v) for v in value)
          if isinstance(value, dict):
              return tuple(sorted((k, freeze(v)) for k, v in value.items()))
          return value
      return len({freeze(c) for c in configs})
hints:
- Превратите списки в кортежи, а словарь — в отсортированный кортеж пар.
explanation: Ключ множества должен быть хешируемым целиком, включая вложенные значения.
check:
  kind: calls
  function: count_unique
  cases:
  - calls:
    - args:
      - - {lr: 0.1, layers: [64, 32]}
        - {layers: [64, 32], lr: 0.1}
        - {lr: 0.01, layers: [64, 32]}
      save: v
    assertions:
    - {op: eq, left: v, value: 2}
  - calls:
    - {args: [[]], save: v}
    assertions:
    - {op: eq, left: v, value: 0}
~~~

#### Задача 2.2. Быстрая проверка вхождения

~~~ml
kind: task
id: d1-missing-ids
skill: py_structures
type: code
difficulty: 1
prompt: |
  missing(requested, known) возвращает элементы requested, которых нет в known, сохраняя исходный порядок и повторы. Текущая версия быстрая, но теряет порядок и дубликаты. Исправьте, оставив сложность O(n + m).
starter: |
  def missing(requested, known):
      return list(set(requested) - set(known))
solution: |
  def missing(requested, known):
      known_set = set(known)
      return [x for x in requested if x not in known_set]
explanation: Множество нужно только для known (поиск O(1) в среднем); requested обходим списком, чтобы сохранить порядок и повторы.
check:
  kind: calls
  function: missing
  cases:
  - calls:
    - {args: [[3, 1, 4, 1, 5], [1, 5]], save: v}
    assertions:
    - {op: eq, left: v, value: [3, 4]}
  - calls:
    - {args: [[], [1]], save: v}
    assertions:
    - {op: eq, left: v, value: []}
  - calls:
    - {args: [[9, 2, 9, 7], [7]], save: v}
    assertions:
    - {op: eq, left: v, value: [9, 2, 9]}
~~~

### Тема 1.3. NumPy: view и copy, fancy indexing, векторизация

**View или copy.** Базовые срезы (`a[1:3]`, `a[:, 0]`, `a.reshape(...)`, `a.T`) возвращают **представление** (view): общий буфер памяти, изменения видны в исходном массиве. **Fancy indexing** (список/массив индексов, `a[[0, 2]]`) и **булевы маски** (`a[a > 0]`) всегда создают **копию**. Проверка: `np.shares_memory(a, b)` или `b.base is a`.

Важная тонкость: присваивание через маску `a[a > 0] = 0` меняет сам `a` (это `__setitem__`), а `b = a[a > 0]; b[:] = 0` — нет.

**Векторизация.** Операции над целыми массивами исполняются в C без Python-цикла: `np.where(x > 0, x, 0)` вместо цикла с if, broadcasting вместо вложенных циклов. Ускорение — на порядки.

```python
import numpy as np
a = np.arange(6)
v = a[1:4]; v[0] = 100      # a[1] тоже станет 100
c = a[[1, 2]]; c[0] = -1     # a не изменится
```

#### Тест 1.3

~~~ml
kind: task
id: d1-np-view-predict
skill: numpy_pandas_core
type: predict
prompt: |
  import numpy as np
  a = np.arange(5)
  b = a[1:3]
  b[0] = 9
  c = a[[3, 4]]
  c[0] = 7
  print(a.tolist())
expected: '[0, 9, 2, 3, 4]'
explanation: Срез — view (изменение видно в a), fancy indexing — копия.
~~~

~~~ml
kind: task
id: d1-np-copy-multi
skill: numpy_pandas_core
type: multi
prompt: Какие операции возвращают копию данных, а не view?
options:
- {id: '0', text: "a[a > 0]"}
- {id: '1', text: "a[::2]"}
- {id: '2', text: "a[[0, 2, 4]]"}
- {id: '3', text: "a.reshape(2, -1) для непрерывного массива"}
correct: ['0', '2']
explanation: Булевы маски и fancy indexing создают копию; срезы и reshape непрерывного массива — view.
~~~

~~~ml
kind: task
id: d1-np-vector-written
skill: numpy_pandas_core
type: written
difficulty: 2
prompt: |
  Перепишите без Python-цикла и объясните, почему так быстрее:
  out = []
  for x in arr:
      out.append(x * 2 if x > 0 else 0)
rubric:
- {id: code, points: 50, full: "Даёт векторизованный вариант: np.where(arr > 0, arr * 2, 0)"}
- {id: why, points: 50, full: "Объясняет: цикл идёт в C над непрерывным буфером, без интерпретации байткода и упаковки чисел в объекты Python"}
explanation: Векторизация убирает накладные расходы интерпретатора на каждый элемент.
~~~

### Тема 1.4. Pandas: groupby().transform(), shift и утечки во времени

**agg против transform.** `df.groupby('user')['amount'].mean()` возвращает одну строку на группу. `.transform('mean')` возвращает Series **той же длины и с тем же индексом**, что и df, — его можно сразу записать в новый столбец.

**shift.** `shift(1)` берёт значение **предыдущей** строки (прошлое — безопасный признак). `shift(-1)` — **следующей** строки, т. е. будущее: такой признак — утечка, если только это не целевая переменная. Внутри групп: `df.groupby('user')['amount'].shift(1)`, предварительно отсортировав по времени.

**Утечка в агрегатах.** Среднее по всей группе через transform включает текущую и будущие строки. Для признаков на момент события используют `shift(1)` + `expanding().mean()` или rolling-окна внутри группы.

```python
df = df.sort_values(['user', 'ts'])
df['prev_amount'] = df.groupby('user')['amount'].shift(1)
df['past_mean'] = (df.groupby('user')['amount']
                     .transform(lambda s: s.shift(1).expanding().mean()))
```

#### Тест 1.4

~~~ml
kind: task
id: d1-pd-transform-single
skill: numpy_pandas_core
type: single
prompt: Чем df.groupby('user')['x'].transform('mean') отличается от .mean()?
options:
- {id: '0', text: Ничем, это синонимы}
- {id: '1', text: transform возвращает Series длины df с исходным индексом}
- {id: '2', text: transform считает медиану}
correct: ['1']
explanation: agg сворачивает группу в одно значение, transform «размножает» результат на все строки группы.
~~~

~~~ml
kind: task
id: d1-pd-shift-predict
skill: numpy_pandas_core
type: predict
prompt: |
  import pandas as pd
  df = pd.DataFrame({"u": ["a", "a", "b", "a"], "x": [1, 2, 3, 4]})
  print(df.groupby("u")["x"].shift(1).fillna(0).astype(int).tolist())
expected: '[0, 1, 0, 2]'
explanation: Внутри группы a предыдущие значения — нет, 1, 2; у b предыдущего нет.
~~~

~~~ml
kind: task
id: d1-pd-leak-single
skill: sklearn_pipelines
type: single
prompt: Какой признак для прогноза оттока на дату события содержит утечку?
options:
- {id: '0', text: "groupby('user')['spend'].shift(1)"}
- {id: '1', text: "groupby('user')['spend'].shift(-1)"}
- {id: '2', text: "groupby('user')['spend'].transform(lambda s: s.shift(1).rolling(3).mean())"}
correct: ['1']
explanation: shift(-1) подставляет значение из будущего.
~~~

#### Задача 4.1. Лаг внутри группы на чистом Python

~~~ml
kind: task
id: d1-group-lag
skill: numpy_pandas_core
type: code
difficulty: 2
prompt: |
  Реализуйте аналог df.groupby(key)[value].shift(1) без pandas: group_lag(keys, values) возвращает список той же длины, где для каждой позиции стоит предыдущее значение с тем же ключом или None. Строки уже отсортированы по времени.
starter: |
  def group_lag(keys, values):
      pass
solution: |
  def group_lag(keys, values):
      last = {}
      out = []
      for k, v in zip(keys, values):
          out.append(last.get(k))
          last[k] = v
      return out
hints:
- Храните последнее увиденное значение для каждого ключа в словаре.
explanation: Это тот же shift(1) внутри групп — признак использует только прошлое.
check:
  kind: calls
  function: group_lag
  cases:
  - calls:
    - {args: [[a, a, b, a, b], [1, 2, 3, 4, 5]], save: v}
    assertions:
    - {op: eq, left: v, value: [null, 1, null, 2, 3]}
  - calls:
    - {args: [[], []], save: v}
    assertions:
    - {op: eq, left: v, value: []}
~~~

### Тема 1.5. Sklearn: fit/transform, ColumnTransformer, Pipeline, predict_proba

**fit_transform и transform.** `fit` учит параметры (среднее, словарь категорий) **только на train**; `transform` применяет их к train/val/test. `fit_transform` на тесте или на всём датасете до split — утечка.

**ColumnTransformer** применяет разную обработку к разным столбцам: числовые → `SimpleImputer` + `StandardScaler`, категориальные → `OneHotEncoder(handle_unknown='ignore')`.

**Pipeline с именованными шагами** собирает предобработку и модель в один объект: `fit` вызывается на train, при кросс-валидации предобработка переобучается внутри каждого фолда. Параметры шагов адресуются как `model__C`, `prep__num__scaler`; шаг достаётся через `pipe.named_steps['model']`.

**predict_proba** возвращает массив (n, n_classes); вероятность положительного класса — `[:, 1]` (порядок — в `classes_`). Метрики ранжирования (ROC-AUC) считают по вероятностям, а не по `predict`.

```python
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression

prep = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")),
                      ("scaler", StandardScaler())]), num_cols),
    ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
])
pipe = Pipeline([("prep", prep), ("model", LogisticRegression(max_iter=1000))])
pipe.fit(X_train, y_train)
proba = pipe.predict_proba(X_test)[:, 1]
```

#### Тест 1.5

~~~ml
kind: task
id: d1-sk-transform-single
skill: sklearn_pipelines
type: single
prompt: Как правильно масштабировать train и test?
options:
- {id: '0', text: "scaler.fit_transform(X_train); scaler.fit_transform(X_test)"}
- {id: '1', text: "scaler.fit_transform(X_train); scaler.transform(X_test)"}
- {id: '2', text: "scaler.fit(X_all) до разбиения, потом transform обоих"}
correct: ['1']
explanation: Параметры масштабирования берутся только из train.
~~~

~~~ml
kind: task
id: d1-sk-params-single
skill: sklearn_pipelines
type: single
prompt: "Pipeline([('prep', ColumnTransformer([('num', StandardScaler(), cols)])), ('model', LogisticRegression())]). Как задать C в GridSearchCV?"
options:
- {id: '0', text: "{'C': [0.1, 1]}"}
- {id: '1', text: "{'model__C': [0.1, 1]}"}
- {id: '2', text: "{'LogisticRegression.C': [0.1, 1]}"}
correct: ['1']
explanation: Параметры шагов адресуются как <имя шага>__<параметр>.
~~~

~~~ml
kind: task
id: d1-sk-proba-predict
skill: sklearn_pipelines
type: predict
prompt: |
  У бинарного классификатора clf.classes_ = [0, 1], а X_test содержит 50 строк.
  Что напечатает print(clf.predict_proba(X_test).shape)?
expected: '(50, 2)'
explanation: По столбцу на каждый класс; вероятность класса 1 — [:, 1].
~~~

#### Задача 5.1. Масштабирование без утечки

~~~ml
kind: task
id: d1-standardize
skill: sklearn_pipelines
type: code
difficulty: 1
prompt: |
  standardize(train, test) должна вернуть стандартизованный test, используя среднее и стандартное отклонение (по генеральной совокупности, ddof=0) только из train. Если std = 0, делите на 1.
starter: |
  def standardize(train, test):
      data = train + test
      mean = sum(data) / len(data)
      std = (sum((x - mean) ** 2 for x in data) / len(data)) ** 0.5
      return [(x - mean) / std for x in test]
solution: |
  def standardize(train, test):
      mean = sum(train) / len(train)
      std = (sum((x - mean) ** 2 for x in train) / len(train)) ** 0.5
      std = std or 1.0
      return [(x - mean) / std for x in test]
explanation: Статистики считаются только на train — так же, как StandardScaler.fit на train и transform на test.
check:
  kind: calls
  function: standardize
  cases:
  - calls:
    - {args: [[1, 3], [2, 4]], save: v}
    assertions:
    - {op: eq, left: v, value: [0.0, 2.0]}
  - calls:
    - {args: [[5, 5], [6]], save: v}
    assertions:
    - {op: eq, left: v, value: [1.0]}
~~~

#### Задача 5.2. Собрать Pipeline (письменно)

~~~ml
kind: task
id: d1-pipeline-written
skill: sklearn_pipelines
type: written
difficulty: 2
prompt: |
  Датасет: числовые признаки age, income (есть пропуски) и категориальный city. Целевая — default (0/1). Напишите код Pipeline с ColumnTransformer и LogisticRegression, обучение и расчёт ROC-AUC на тесте.
rubric:
- {id: split, points: 20, full: "Сначала train_test_split (желательно stratify=y), всё fit — только на train"}
- {id: ct, points: 30, full: "ColumnTransformer: для числовых SimpleImputer + StandardScaler, для city OneHotEncoder(handle_unknown='ignore')"}
- {id: pipe, points: 25, full: "Pipeline с именованными шагами prep и model, fit на X_train, y_train"}
- {id: auc, points: 25, full: "roc_auc_score(y_test, pipe.predict_proba(X_test)[:, 1]), а не по predict"}
explanation: Сверьте свой код с примером из теории темы 1.5.
~~~

### Тема 1.6. Разбор ошибок TechCertify

На тесте TechCertify ошибки были в трёх местах: изменяемый аргумент по умолчанию в `add_item`, сборка sklearn Pipeline (импорты из правильных модулей) и поиск утечки. Шпаргалка по импортам:

- `Pipeline`, `make_pipeline` — `sklearn.pipeline`;
- `ColumnTransformer`, `make_column_transformer` — `sklearn.compose`;
- `StandardScaler`, `OneHotEncoder` — `sklearn.preprocessing`;
- `SimpleImputer` — `sklearn.impute`;
- `train_test_split`, `cross_val_score`, `GridSearchCV` — `sklearn.model_selection`.

Типичные источники утечки: масштабирование/импутация/отбор признаков до split; target encoding по всему датасету; признаки из будущего (`shift(-1)`, агрегаты по всей истории); случайный split для временных рядов; дубликаты объектов в train и test.

#### Тест 1.6

~~~ml
kind: task
id: d1-imports-single
skill: sklearn_pipelines
type: single
prompt: Откуда импортируется ColumnTransformer?
options:
- {id: '0', text: sklearn.pipeline}
- {id: '1', text: sklearn.compose}
- {id: '2', text: sklearn.preprocessing}
correct: ['1']
explanation: ColumnTransformer живёт в sklearn.compose, Pipeline — в sklearn.pipeline.
~~~

~~~ml
kind: task
id: d1-leak-multi
skill: sklearn_pipelines
type: multi
prompt: Что из этого приводит к утечке данных?
options:
- {id: '0', text: SelectKBest.fit на всём датасете до кросс-валидации}
- {id: '1', text: StandardScaler внутри Pipeline при cross_val_score}
- {id: '2', text: Случайный KFold для прогноза продаж по датам}
- {id: '3', text: Target encoding категорий по всему датасету}
correct: ['0', '2', '3']
explanation: Pipeline внутри CV переобучает предобработку на каждом фолде — это правильный способ.
~~~

#### Задача 6.1. Ревью кода с утечками

~~~ml
kind: task
id: d1-leak-review
skill: sklearn_pipelines
type: review
difficulty: 2
prompt: Найдите все утечки и ошибки в коде и предложите исправленную версию.
starter: |
  from sklearn.preprocessing import StandardScaler
  from sklearn.model_selection import train_test_split
  from sklearn.linear_model import LogisticRegression

  df["next_spend"] = df.groupby("user")["spend"].shift(-1)
  X = StandardScaler().fit_transform(df[["age", "spend", "next_spend"]].fillna(0))
  X_train, X_test, y_train, y_test = train_test_split(X, df["churn"])
  model = LogisticRegression().fit(X_train, y_train)
  print(model.score(X_test, y_test))
rubric:
- {id: future, points: 35, full: "next_spend через shift(-1) — признак из будущего, его нужно убрать или заменить на shift(1)", critical: true}
- {id: scaler, points: 35, full: "Скейлер обучен до split на всех данных — перенести в Pipeline и fit только на train"}
- {id: split, points: 15, full: "Для поведенческих данных split по времени (или по пользователю), stratify для несбалансированного churn"}
- {id: metric, points: 15, full: "accuracy через score неинформативна при дисбалансе — считать ROC-AUC по predict_proba"}
explanation: Главная утечка — признак из будущего, вторая — предобработка до разбиения.
~~~

## Закрепление

### 1.7. Контрольное интервью

Закройте теорию. Ответьте на три вопроса интервьюера так, как ответили бы вслух: сначала прогноз, затем объяснение и исправление.

### Итоговый тест

~~~ml
kind: task
id: d1-final-cache-predict
skill: py_internals
type: predict
prompt: |
  def fetch(key, cache={}):
      if key not in cache:
          cache[key] = len(cache)
      return cache[key]

  fetch("a"); fetch("b")
  print(fetch("c"), fetch("a"))
expected: '2 0'
explanation: cache — общий словарь всех вызовов; "c" получает индекс 2, "a" уже есть с 0.
~~~

~~~ml
kind: task
id: d1-final-unhashable-single
skill: py_structures
type: single
prompt: "Что произойдёт при вызове fetch(['a', 'b']) для функции из предыдущего вопроса?"
options:
- {id: '0', text: Вернётся 0}
- {id: '1', text: "TypeError: unhashable type: 'list'"}
- {id: '2', text: KeyError}
correct: ['1']
explanation: Проверка key in cache вычисляет hash ключа, а список нехешируем.
~~~

~~~ml
kind: task
id: d1-final-np-predict
skill: numpy_pandas_core
type: predict
prompt: |
  import numpy as np
  x = np.zeros(4, dtype=int)
  y = x[x == 0]
  y[:] = 5
  z = x[:2]
  z[:] = 1
  print(x.tolist(), y.tolist())
expected: '[1, 1, 0, 0] [5, 5, 5, 5]'
explanation: Маска дала копию (x не изменился через y), срез — view (первые два элемента стали 1).
~~~

### Итоговые задачи

~~~ml
kind: task
id: d1-final-memo
skill: py_internals
type: code
difficulty: 2
prompt: |
  Перепишите memo_sum(values, cache=None): функция возвращает сумму элементов values и кэширует результат по содержимому. values — список чисел (нехешируемый!). Кэш по умолчанию создаётся на каждый вызов; если cache передан явно, он переиспользуется. Функция возвращает пару [сумма, число записей в кэше].
starter: |
  def memo_sum(values, cache={}):
      if values not in cache:
          cache[values] = sum(values)
      return [cache[values], len(cache)]
solution: |
  def memo_sum(values, cache=None):
      if cache is None:
          cache = {}
      key = tuple(values)
      if key not in cache:
          cache[key] = sum(values)
      return [cache[key], len(cache)]
hints:
- Ключ — tuple(values).
- Не используйте изменяемый объект как значение по умолчанию.
explanation: Две ошибки контрольного интервью в одной функции — общий кэш и нехешируемый ключ.
check:
  kind: calls
  function: memo_sum
  bindings:
    shared: {}
  cases:
  - calls:
    - {args: [[1, 2, 3]], save: a}
    - {args: [[4]], save: b}
    assertions:
    - {op: eq, left: a, value: [6, 1]}
    - {op: eq, left: b, value: [4, 1]}
  - bindings:
      shared: {}
    calls:
    - {args: [[1, 2], {ref: shared}], save: a}
    - {args: [[3], {ref: shared}], save: b}
    - {args: [[1, 2], {ref: shared}], save: c}
    assertions:
    - {op: eq, left: c, value: [3, 2]}
~~~

~~~ml
kind: task
id: d1-final-pipeline-oral
skill: sklearn_pipelines
type: written
difficulty: 3
prompt: |
  Интервьюер: «Соберите пайплайн без утечек для прогноза оттока: числовые и категориальные признаки, пропуски, подбор C через кросс-валидацию». Напишите код и проговорите, где именно могла бы появиться утечка.
rubric:
- {id: split, points: 20, full: "Отложенный test отделён до любых fit; для данных во времени — split по времени"}
- {id: pipe, points: 30, full: "Вся предобработка (imputer, scaler, OHE) — внутри Pipeline/ColumnTransformer"}
- {id: cv, points: 25, full: "GridSearchCV по pipeline с параметром model__C, предобработка переобучается в каждом фолде"}
- {id: eval, points: 25, full: "Финальная оценка один раз на test по predict_proba (ROC-AUC/PR-AUC)"}
explanation: Это третий вопрос контрольного интервью — его стоит уметь рассказать за 3–4 минуты.
~~~

## Банк контроля

~~~ml
kind: task
id: d1-ctrl-defaults
skill: py_internals
type: predict
pool: control
prompt: |
  def tag(x, seen=set()):
      seen.add(x)
      return len(seen)
  tag(1); tag(2); tag(1)
  print(tag(3))
expected: '3'
explanation: "Множество seen общее для всех вызовов, в нём {1, 2, 3}."
~~~

~~~ml
kind: task
id: d1-ctrl-copy
skill: py_internals
type: predict
pool: control
prompt: |
  rows = [[0, 0]] * 2
  rows[1][0] = 7
  print(rows)
expected: '[[7, 0], [7, 0]]'
explanation: Обе строки — один и тот же список.
~~~

~~~ml
kind: task
id: d1-ctrl-hash
skill: py_structures
type: single
pool: control
prompt: Какой из ключей вызовет TypeError в dict?
options:
- {id: '0', text: "('a', 1)"}
- {id: '1', text: "('a', [1])"}
- {id: '2', text: "frozenset({'a'})"}
correct: ['1']
explanation: Кортеж хешируем, только если все его элементы хешируемы.
~~~

~~~ml
kind: task
id: d1-ctrl-np
skill: numpy_pandas_core
type: predict
pool: control
prompt: |
  import numpy as np
  a = np.arange(4)
  b = a[::2]
  b += 10
  print(a.tolist())
expected: '[10, 1, 12, 3]'
explanation: Срез с шагом — view, += меняет исходный массив.
~~~

~~~ml
kind: task
id: d1-ctrl-shift
skill: numpy_pandas_core
type: single
pool: control
prompt: Какой вызов даёт для каждой строки значение предыдущей транзакции того же пользователя?
options:
- {id: '0', text: "df.groupby('user')['amt'].shift(-1)"}
- {id: '1', text: "df.sort_values('ts').groupby('user')['amt'].shift(1)"}
- {id: '2', text: "df.groupby('user')['amt'].transform('last')"}
correct: ['1']
explanation: Нужна сортировка по времени и shift(1) внутри группы.
~~~

~~~ml
kind: task
id: d1-ctrl-pipeline
skill: sklearn_pipelines
type: single
pool: control
prompt: Почему StandardScaler лучше держать внутри Pipeline при cross_val_score?
options:
- {id: '0', text: Так быстрее считается}
- {id: '1', text: Скейлер обучается только на обучающей части каждого фолда}
- {id: '2', text: Иначе cross_val_score выдаёт ошибку}
correct: ['1']
explanation: Pipeline переобучает предобработку внутри каждого фолда, исключая утечку из валидационной части.
~~~

~~~ml
kind: task
id: d1-ctrl-leak
skill: sklearn_pipelines
type: written
pool: control
prompt: Назовите три способа получить утечку данных в табличной задаче и как закрыть каждый.
rubric:
- {id: prep, points: 34, full: "Предобработка/отбор признаков до split — перенос в Pipeline, fit только на train"}
- {id: future, points: 33, full: "Признаки из будущего (shift(-1), агрегаты по всей истории) — только прошлые окна, shift(1)"}
- {id: split, points: 33, full: "Неправильный split (случайный для временных рядов, один пользователь в train и test) — TimeSeriesSplit/GroupKFold"}
explanation: Любые три корректных источника с исправлением засчитываются.
~~~

~~~ml
kind: task
id: d1-ctrl-gil
skill: py_internals
type: single
pool: control
prompt: Что ускорит CPU-bound предобработку на чистом Python на 8-ядерной машине?
options:
- {id: '0', text: ThreadPoolExecutor с 8 потоками}
- {id: '1', text: ProcessPoolExecutor или multiprocessing}
- {id: '2', text: asyncio}
correct: ['1']
explanation: Потоки упираются в GIL; процессы имеют свои интерпретаторы.
~~~
