## Итераторы и батчи

[Python 3.12 · Iterators and Generators](https://docs.python.org/3.12/tutorial/classes.html#generators) и [itertools](https://docs.python.org/3.12/library/itertools.html). Задания адаптированы к потоку предсказаний.

~~~ml
kind: text
id: iterators-mechanism
minutes: 13
summary: true
body: |
  Рассмотри `iter([1, 2, 3])`. Первый вызов `next` вернёт 1, второй вернёт 2. Итератор удерживает позицию. Передача того же объекта другой функции не создаёт новый проход. Генератор продолжает исполнение после последнего `yield`.
  
  В батчинге важно сохранить неполный последний батч. При размере 2 и входе из пяти элементов выход содержит группы из 2, 2 и 1 элемента. Для бесконечного итератора буфер должен быть ограничен размером батча.
~~~

~~~ml
kind: slot
id: iterators-predict-slot
skill: iterators
type: predict
pool: practice
difficulty: 1
quota: 1
minutes: 10
~~~

~~~ml
kind: task
id: iterators-predict
revision: 1
family: iterators-predict-family
skill: iterators
type: predict
pool: practice
difficulty: 1
prompt: "Дано it = iter([4, 8, 15]); next(it); print(list(it)). Введи вывод как в Python."
expected: "[8, 15]"
explanation: Итератор после next продолжает обход с 8.
~~~

~~~ml
kind: slot
id: iterators-batches-slot
skill: iterators
type: code
pool: practice
difficulty: 1
quota: 1
minutes: 35
~~~

~~~ml
kind: task
id: iterators-batches
example_result: |
  batches([1, 2, 3], 2) → [[1, 2], [3]]. Остаток короче размера батча тоже нужен.
revision: 1
family: iterators-batches-family
skill: iterators
type: code
pool: practice
difficulty: 1
prompt: "Разбей конечный вход на списки размера size. Сохрани последний неполный батч. size положителен. Для локальной проверки верни список батчей. После этого отдельно перепиши решение с yield."
starter: |
  def batches(values, size):
      pass
solution: |
  def batches(values, size):
      result = []
      buffer = []
      for item in values:
          buffer.append(item)
          if len(buffer) == size:
              result.append(buffer)
              buffer = []
      if buffer:
          result.append(buffer)
      return result
check:
  kind: calls
  function: batches
  cases:
    - calls:
        - {args: [[1,2,3],2], save: result}
      assertions:
        - {op: eq, left: result, value: [[1,2],[3]]}
    - calls:
        - {args: [[],2], save: result}
      assertions:
        - {op: eq, left: result, value: []}
    - calls:
        - {args: [[1,2],1], save: result}
      assertions:
        - {op: eq, left: result, value: [[1],[2]]}
explanation: Сверь условие и граничные примеры. Желательно объяснить решение вслух.
~~~

~~~ml
kind: slot
id: iterators-generator-slot
skill: iterators
type: written
pool: practice
difficulty: 1
quota: 1
minutes: 20
~~~

~~~ml
kind: task
id: iterators-generator
revision: 1
family: iterators-generator-family
skill: iterators
type: written
pool: practice
difficulty: 1
prompt: "Как изменить решение с батчами для бесконечного источника? Что будет, если после первого прохода повторно использовать тот же исчерпанный генератор?"
rubric:
  - {id: first, points: 50, full: "Предлагает выдавать группы по yield с ограниченным буфером"}
  - {id: second, points: 50, full: "Объясняет необходимость создать новый источник для нового прохода"}
reference: "После заполнения буфера вернуть его через yield и завести новый. Исчерпанный генератор завершён, для нового прохода нужен новый экземпляр."
explanation: Сверь оба критерия и выпиши пропущенное звено.
~~~

