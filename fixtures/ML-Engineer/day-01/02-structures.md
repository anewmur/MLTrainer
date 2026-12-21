## Два имени одного списка

~~~ml
kind: text
id: identity-theory
minutes: 4
summary: true
body: |
  Присваивание b = a связывает новое имя с тем же объектом. Изменение общего списка видно через оба имени.

  [Python 3.12 FAQ · изменение общего списка](https://docs.python.org/3.12/faq/programming.html#why-did-changing-list-y-also-change-list-x)
~~~

~~~ml
kind: slot
id: identity-predict-slot
skill: identity
pool: practice
type: predict
difficulty: 1
quota: 1
minutes: 3
~~~

~~~ml
kind: task
id: identity-predict
revision: 1
family: python-faq-list-alias
pool: practice
skill: identity
difficulty: 1
type: predict
prompt: "Что напечатает len(a) после a = []; b = a; b.append(7)? Введи одно число."
expected: 1
explanation: a и b обозначают один список. append добавляет элемент в него.
~~~

Задача адаптирована из Python FAQ по ссылке выше.

~~~ml
kind: task
id: identity-review
revision: 1
family: shared-buffer-review
pool: practice
skill: identity
difficulty: 1
type: review
prompt: Найди причину изменения входного списка и предложи исправление.
starter: |
  def normalized(values):
      result = values
      result.sort()
      return result
rubric:
  - {id: alias, points: 50, full: Указывает, что result и values ссылаются на один объект}
  - {id: fix, points: 50, full: Предлагает sorted(values) или создание копии перед сортировкой}
reference: Используй sorted(values), если контракт запрещает менять вход.
explanation: list.sort изменяет список на месте.
~~~

~~~ml
kind: task
id: identity-written
revision: 1
family: rebinding-versus-mutation
pool: practice
skill: identity
difficulty: 1
type: written
prompt: Чем замена b на новый список отличается от вызова b.clear(), если перед этим выполнено b = a?
rubric:
  - {id: rebind, points: 50, full: Новая привязка b оставляет объект a прежним}
  - {id: mutation, points: 50, full: clear очищает общий объект и это видно через a}
reference: Перепривязка меняет имя, clear меняет содержимое общего объекта.
explanation: Привязка имени и изменение объекта наблюдаются по-разному.
~~~

~~~ml
kind: task
id: identity-control-output
revision: 1
family: list-slice-vs-alias
pool: control
skill: identity
difficulty: 1
type: predict
prompt: |
  Что напечатает print(len(a), len(b), len(c)) после следующих строк?
  a = [0]
  b = a[:]
  c = a
  b.append(1)
  c.extend([2, 3])
  Введите три числа через пробел.
expected: "3 2 3"
explanation: Срез создаёт отдельный список b. Переменная c ссылается на тот же список, что и a.
~~~

Контрольная задача адаптирована из [документации Python 3.12 о списках и срезах](https://docs.python.org/3.12/tutorial/introduction.html#lists).
