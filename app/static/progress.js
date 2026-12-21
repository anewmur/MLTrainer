"use strict";
function practicePanel() {
  const skills = select(
    state.stats.map((s) => [s.id, s.title + " · " + s.available + " новых"]),
  );
  const type = select([["", "Любой тип"], ...Object.entries(labels)]);
  const level = select([
    ["0", "Любая сложность"],
    ["1", "1"],
    ["2", "2"],
    ["3", "3"],
  ]);
  async function next(sid, kind = "", difficulty = 0) {
    await flushNotes();
    const data = await api(
      "practice/" + sid + "?kind=" + kind + "&difficulty=" + difficulty,
      {},
    );
    course = data.course;
    await refresh();
    const dest = taskNames().find(({ t }) => t.id === data.item);
    if (!dest) throw Error("Задание недоступно после обновления главы.");
    await jump(dest.s.id, dest.t.id);
  }
  page.append(
    box(
      "Практика по навыку",
      skills,
      row(type, level),
      btn(
        "Подобрать задание",
        () => next(skills.value, type.value, level.value),
        "primary",
      ),
    ),
  );
  page.append(el("h2", "Очередь навыков"));
  if (!state.due.length)
    page.append(el("p", "После первой сдачи здесь появится дата повторения."));
  const queue = [...state.due].sort(
    (a, b) => Number(b.ready) - Number(a.ready) || a.date.localeCompare(b.date),
  );
  for (const item of queue) {
    const change = async (body) => {
      await api("schedule/" + item.skill, body);
      await refresh();
      render();
    };
    const when = item.disabled
      ? "Расписание отключено"
      : item.early
        ? "Решено три других задачи"
        : (item.ready ? "Пора повторить · " : "Следующее повторение · ") +
          new Date(item.date).toLocaleString("ru-RU");
    const interval = select([
      ["1", "Через день"],
      ["3", "Через 3 дня"],
      ["7", "Через неделю"],
      ["14", "Через 2 недели"],
      ["30", "Через месяц"],
    ]);
    const opts = row(
      btn("Новая задача", () => next(item.skill), item.ready ? "primary" : ""),
      btn(item.disabled ? "Включить" : "Отключить", () =>
        change({ disabled: !item.disabled }),
      ),
    );
    if (!item.disabled)
      opts.append(
        interval,
        btn("Отложить", () => change({ days: +interval.value })),
        btn("По расписанию", () => change({})),
      );
    const prior = taskNames().filter(
      ({ t }) => t.skill === item.skill && t.state.answer != null,
    );
    const b = box(item.title, el("small", when), opts);
    if (prior.length)
      b.append(
        details(
          "Открыть прежнее задание вручную",
          ...prior.map(({ t, s }) => btn(t.id, () => jump(s.id, t.id))),
        ),
      );
    page.append(b);
  }
}
