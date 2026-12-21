## Исключения и управление ресурсами

[Python 3.12 · Errors and Exceptions](https://docs.python.org/3.12/tutorial/errors.html) и [contextlib](https://docs.python.org/3.12/library/contextlib.html). Примеры адаптированы к обработке событий.

~~~ml
kind: text
id: errors-mechanism
minutes: 15
summary: true
body: |
  Граница обработки ошибок совпадает с границей ожидаемого сбоя. Если одна строка имеет неверный формат, перехватывай ожидаемое исключение вокруг преобразования этой строки. Сбой чтения, записи или программирования должен остаться видимым.
  
  Оператор `with` даёт объекту зафиксировать вход в контекст и выход из него. Проверь этот механизм на `with open(...)` в своей среде: даже если внутри возникло исключение, после выхода файловый объект закрыт.
~~~

~~~ml
kind: slot
id: errors-invalid-slot
skill: resources
type: code
pool: practice
difficulty: 1
quota: 1
minutes: 35
~~~

~~~ml
kind: task
id: errors-invalid
example_result: |
  parse_values(['3', 'x', '5']) → [3, None, 5]. На месте ошибки оставляем None, затем продолжаем разбор.
revision: 1
family: errors-invalid-family
skill: resources
type: code
pool: practice
difficulty: 1
prompt: "Преобразуй список строк в целые числа. Вместо каждой строки, которую int не принимает, сохрани None. Порядок и длина сохраняются."
starter: |
  def parse_values(values):
      pass
solution: |
  def parse_values(values):
      result = []
      for value in values:
          try:
              result.append(int(value))
          except ValueError:
              result.append(None)
      return result
check:
  kind: calls
  function: parse_values
  cases:
    - calls:
        - {args: [["1","oops","-2",""]], save: result}
      assertions:
        - {op: eq, left: result, value: [1,null,-2,null]}
    - calls:
        - {args: [[]], save: result}
      assertions:
        - {op: eq, left: result, value: []}
    - calls:
        - {args: [["  12  ","3.5"]], save: result}
      assertions:
        - {op: eq, left: result, value: [12,null]}
explanation: Сверь условие и граничные примеры. Желательно объяснить решение вслух.
~~~

~~~ml
kind: slot
id: errors-review-slot
skill: resources
type: review
pool: practice
difficulty: 1
quota: 1
minutes: 20
~~~

~~~ml
kind: task
id: errors-review
revision: 1
family: errors-review-family
skill: resources
type: review
pool: practice
difficulty: 1
prompt: Какие дефекты есть в коде? Объясни, какие ошибки перехватывать и как закрыть файл.
starter: |
  def read_count(path):
      try:
          file = open(path, encoding="utf-8")
          count = int(file.readline())
          file.close()
          return count
      except Exception:
          return 0
rubric:
  - {id: resource, points: 50, full: Предлагает with и объясняет выход при исключении}
  - {id: scope, points: 50, full: Различает ожидаемую ошибку формата и ошибку ввода-вывода}
reference: Читать в with-блоке. По контракту отдельно обработать ValueError, а сбой открытия вернуть вызывающему коду или обработать явно.
explanation: При сбое перед close файл остаётся открытым, а широкий except смешивает разные причины.
~~~

~~~ml
kind: slot
id: errors-context-slot
skill: resources
type: written
pool: practice
difficulty: 1
quota: 1
minutes: 15
~~~

~~~ml
kind: task
id: errors-context
revision: 1
family: errors-context-family
skill: resources
type: written
pool: practice
difficulty: 1
prompt: "Что сделает __exit__, если внутри with возникло исключение? Как контекстный менеджер может его подавить?"
rubric:
  - {id: first, points: 50, full: "Указывает вызов __exit__ при входе в тело и последующем исключении"}
  - {id: second, points: 50, full: "Объясняет подавление истинным возвратом и распространение при ложном"}
reference: "После успешного __enter__ исключение передаётся в __exit__. Истинный возвращаемый результат подавляет исключение. Иначе оно распространяется."
explanation: Сверь оба критерия и выпиши пропущенное звено.
~~~

