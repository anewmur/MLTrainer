## Почему список переживает вызов?

~~~ml
kind: text
id: default-theory
minutes: 5
summary: true
body: |
  Python вычисляет значение аргумента по умолчанию при выполнении определения функции.
  Повторные вызовы без этого аргумента используют тот же объект.

  [Документация Python 3.12 · Default Argument Values](https://docs.python.org/3.12/tutorial/controlflow.html#default-argument-values)
~~~

~~~ml
kind: code
id: default-example
language: python
body: |
  def append_item(x, items=[]):
      items.append(x)
      return items

  print(append_item(1))
  print(append_item(2))
output: |
  [1]
  [1, 2]
~~~

~~~ml
kind: slot
id: default-choice-slot
skill: defaults
pool: practice
type: single
difficulty: 1
quota: 1
minutes: 3
~~~

~~~ml
kind: task
id: default-choice
example_result: |
  После append_item(1) и append_item(2) второй вызов вернёт [1, 2]. Оба вызова дополняют один список.
revision: 1
family: docs-default-values
pool: practice
skill: defaults
difficulty: 1
type: single
prompt: Когда создаётся список items по умолчанию?
options:
  - {id: call, text: При каждом вызове функции}
  - {id: def, text: При выполнении определения функции}
  - {id: first, text: При первом вызове функции}
correct: [def]
explanation: Объект появляется при выполнении def и переиспользуется.
~~~

~~~ml
kind: slot
id: default-fix-slot
skill: defaults
pool: practice
type: code
difficulty: 1
quota: 1
minutes: 7
~~~

~~~ml
kind: task
id: default-fix
example_result: |
  register_user('Аня') → ['Аня'], затем register_user('Ира') → ['Ира']. Между вызовами журнал не переносится.
revision: 1
family: register-user-from-interview
pool: practice
skill: defaults
difficulty: 1
type: code
prompt: Исправь register_user. Каждый вызов без списка должен получать новый список. Переданный список нужно изменить на месте.
starter: |
  def register_user(user, users=[]):
      users.append(user)
      return users
solution: |
  def register_user(user, users=None):
      if users is None:
          users = []
      users.append(user)
      return users
check:
  kind: calls
  function: register_user
  cases:
    - calls:
        - {args: [a], save: first}
        - {args: [b], save: second}
      assertions:
        - {op: eq, left: first, value: [a]}
        - {op: eq, left: second, value: [b]}
        - {op: is_not, left: first, right: second}
    - bindings: {external: [x]}
      calls:
        - {args: [y, {ref: external}], save: result}
      assertions:
        - {op: eq, left: external, value: [x, y]}
        - {op: is, left: result, right: external}
explanation: Используй None и создавай новый список внутри функции только при users is None.
~~~


~~~ml
kind: task
id: defaults-delayed-control
revision: 1
family: unexpected-batch-cache
pool: control
skill: defaults
difficulty: 1
type: oral
prompt: Почему пустой журнал обработки иногда содержит записи предыдущего запуска?
rubric:
  - {id: cause, points: 50, full: Называет повторное использование объекта из значения по умолчанию как гипотезу}
  - {id: verify, points: 50, full: Предлагает проверить гипотезу последовательными вызовами и наблюдением состояния}
reference: Проверить сигнатуру и сравнить состояние в двух последовательных вызовах без явного журнала.
explanation: Само наблюдение допускает несколько причин. Проверка должна различить их.
~~~