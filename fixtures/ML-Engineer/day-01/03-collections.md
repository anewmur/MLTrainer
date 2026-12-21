## Словарь, множество и порядок

[Python 3.12 · Data Structures](https://docs.python.org/3.12/tutorial/datastructures.html) · упражнения адаптируют примеры со словарями и множествами. Наборы данных синтетические.

~~~ml
kind: text
id: collections-mechanism
minutes: 10
summary: true
body: |
  На входе `["b", "a", "b"]`. Требуется сохранить порядок первого появления. Множество даёт быструю проверку принадлежности, но порядок бери из исходного обхода. Словарь Python сохраняет порядок вставки. При подсчёте частот повторное присваивание существующему ключу его не передвигает.
  
  | Шаг | Значение | Уже встречали | Результат |
  |---|---|---|---|
  | 1 | b | b | b |
  | 2 | a | a, b | b, a |
  | 3 | b | a, b | b, a |
  
  Перед кодом уточни тип элементов и смысл равенства. Для множества нужны хешируемые значения.
~~~

~~~ml
kind: slot
id: collections-unique-slot
skill: collections
type: code
pool: practice
difficulty: 1
quota: 1
minutes: 25
~~~

~~~ml
kind: task
id: collections-unique
example_result: |
  unique(['b', 'a', 'b']) → ['b', 'a']. Вторую b пропускаем, порядок первых вхождений сохраняем.
revision: 1
family: collections-unique-family
skill: collections
type: code
pool: practice
difficulty: 1
prompt: "Верни уникальные строки в порядке первого появления. Вход — список строк."
starter: |
  def unique(items):
      pass
solution: |
  def unique(items):
      return list(dict.fromkeys(items))
check:
  kind: calls
  function: unique
  cases:
    - calls:
        - {args: [["b","a","b"]], save: result}
      assertions:
        - {op: eq, left: result, value: ["b","a"]}
    - calls:
        - {args: [[]], save: result}
      assertions:
        - {op: eq, left: result, value: []}
    - calls:
        - {args: [["a","a"]], save: result}
      assertions:
        - {op: eq, left: result, value: ["a"]}
explanation: Сверь условие и граничные примеры. Желательно объяснить решение вслух.
~~~

~~~ml
kind: slot
id: collections-count-slot
skill: collections
type: code
pool: practice
difficulty: 1
quota: 1
minutes: 25
~~~

~~~ml
kind: task
id: collections-count
example_result: |
  tally(['a', 'a', 'b']) → {'a': 2, 'b': 1}. Для a нужно увеличить старый счётчик.
revision: 1
family: collections-count-family
skill: collections
type: code
pool: practice
difficulty: 1
prompt: "Верни количество появлений каждого идентификатора. Для пустого ввода верни пустой словарь."
starter: |
  def tally(items):
      pass
solution: |
  def tally(items):
      result = {}
      for item in items:
          result[item] = result.get(item, 0) + 1
      return result
check:
  kind: calls
  function: tally
  cases:
    - calls:
        - {args: [["b","a","b"]], save: result}
      assertions:
        - {op: eq, left: result, value: {"b":2,"a":1}}
    - calls:
        - {args: [[]], save: result}
      assertions:
        - {op: eq, left: result, value: {}}
explanation: Сверь условие и граничные примеры. Желательно объяснить решение вслух.
~~~

~~~ml
kind: slot
id: collections-cost-slot
skill: collections
type: written
pool: practice
difficulty: 1
quota: 1
minutes: 15
~~~

~~~ml
kind: task
id: collections-cost
revision: 1
family: collections-cost-family
skill: collections
type: written
pool: practice
difficulty: 1
prompt: "Как изменится сложность удаления повторов, если хранить уже встреченные элементы в списке?"
rubric:
  - {id: first, points: 50, full: "Объясняет линейную проверку принадлежности в списке"}
  - {id: second, points: 50, full: "Указывает среднюю линейную сложность по числу элементов при использовании множества"}
reference: "В списке проверка принадлежности занимает O(k). Для n различных элементов получаем O(n²). Хеширование при обычных условиях даёт ожидаемое O(n) за проход и O(n) памяти."
explanation: Сверь оба критерия и выпиши пропущенное звено.
~~~

