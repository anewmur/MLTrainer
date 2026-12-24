"use strict";
let examCleanup = () => {};

function examResult(result) {
  const container = box(
    result.status === "expired"
      ? "Время истекло"
      : result.status === "training"
        ? "Тренировочная работа"
        : result.mode === "learn"
          ? "Диагностика"
          : "Результаты контроля",
  );
  const rows = result.results;
  if (!rows.length) {
    container.append(el("p", "Работа прервана без оценки."));
    return container;
  }
  const assessed = rows.filter((q) => !q.pending);
  const points = assessed.reduce((n, q) => n + q.score, 0);
  container.append(
    el(
      "p",
      "Проверено " +
        assessed.length +
        " из " +
        rows.length +
        " · набрано " +
        Number(points.toFixed(2)) +
        " · пропусков " +
        rows.filter((q) => q.skipped).length,
    ),
  );
  if (result.mode === "learn" || result.status === "training")
    container.append(el("small", "В подтверждённость и освоение не входит."));
  rows.forEach((q, i) => {
    const verdict = q.skipped
      ? "Пропуск"
      : q.pending
        ? "Ожидает проверки"
        : q.score === 1
          ? "Верно"
          : q.score > 0
            ? Math.round(q.score * 100) + "%"
            : "Ошибка";
    container.append(
      box(
        "",
        el("small", "Задание " + (i + 1)),
        el("strong", verdict, q.score === 1 ? "good" : "warn"),
        el("p", q.prompt),
        el(
          "pre",
          Array.isArray(q.answer) ? q.answer.join(", ") : q.answer || "—",
        ),
        el("p", q.feedback),
      ),
    );
  });
  return container;
}

function takeExam(run) {
  const questions = run.questions;
  let index = run.cursor,
    epoch = Date.now(),
    offset = Date.parse(run.server_time) - Date.now();
  let timeout,
    timer,
    saving = Promise.resolve(),
    live = true,
    locked = false,
    edit = null;
  const prefix = "exam/" + run.id + "/";
  const clock = el("strong", null, "examClock"),
    status = el("small", "Черновик сохранён");
  const numbers = row(),
    sheet = el("div"),
    title = run.mode === "learn" ? "Входная диагностика" : "Контроль";
  page.replaceChildren(row(el("h1", title), clock), numbers, status, sheet);
  const done = (q) =>
    Array.isArray(q.answer) ? q.answer.length > 0 : !!q.answer?.trim();
  function badge() {
    numbers.replaceChildren(
      ...questions.map((q, i) =>
        btn(
          i + 1 + (q.flag ? " ⚑" : "") + (done(q) ? " ✓" : ""),
          () => go(i),
          i === index ? "active" : "",
        ),
      ),
    );
  }
  function snapshot(next = index) {
    const q = questions[index];
    return {
      index,
      answer: q.answer,
      flag: q.flag,
      cursor: next,
      seconds: Math.min(
        21600,
        q.seconds + Math.floor((Date.now() - epoch) / 1000),
      ),
    };
  }
  function save(next = index) {
    clearTimeout(timeout);
    const item = snapshot(next);
    saving = saving
      .catch(() => {})
      .then(async () => {
        if (!live) return;
        await api(prefix+"draft",item);
        status.textContent = "Черновик сохранён";
      })
      .catch((e) => {
        status.textContent = e.message;
        throw e;
      });
    return saving;
  }
  function change(value) {
    questions[index].answer = value;
    badge();
    status.textContent = "Сохраняю…";
    clearTimeout(timeout);
    timeout = setTimeout(() => save().catch(() => {}), 250);
  }
  async function go(next) {
    if (locked || next === index) return;
    locked = true;
    try {
      await save(next);
      questions[index].seconds = snapshot().seconds;
      epoch = Date.now();
      index = next;
      show();
    } finally {
      locked = false;
    }
  }
  function show() {
    edit?.destroy();
    edit = null;
    const q = questions[index];
    badge();
    const flag = btn(q.flag ? "⚑ Снять отметку" : "⚑ Вернуться", async () => {
      q.flag = !q.flag;
      badge();
      flag.textContent = q.flag ? "⚑ Снять отметку" : "⚑ Вернуться";
      await save();
    });
    sheet.replaceChildren(
      row(el("h2", "Задание " + (index + 1) + " из " + questions.length), flag),
      el("pre", q.prompt),
    );
    if (q.type === "review") sheet.append(el("pre", q.starter));
    if (q.options)
      sheet.append(choice({ ...q, id: "exam-" + index }, q.answer, change));
    else if (["code", "project"].includes(q.type)) {
      const editor = el("div"),
        output = el("pre", "Результат пробного запуска появится здесь.");
      if (q.project) {
        const files = JSON.parse(q.answer || q.starter);
        const picker = select(
          Object.keys(files).map((n) => [n, n]),
          q.project.entries[0],
        );
        const open = () => {
          edit?.destroy();
          const file = picker.value;
          edit = codeEditor(
            editor,
            files[file],
            (s) => {
              files[file] = s;
              change(JSON.stringify(files));
            },
            root.classList.contains("dark"),
          );
        };
        picker.onchange = open;
        sheet.append(picker);
        open();
      } else
        edit = codeEditor(
          editor,
          q.answer ?? q.starter,
          change,
          root.classList.contains("dark"),
        );
      sheet.append(
        editor,
        btn("Пробный запуск", async () => {
          const result = await api(prefix + "trial", {
            ...snapshot(),
            answer: q.answer ?? q.starter,
          });
          output.textContent = result.log || "Нет вывода";
        }),
        output,
      );
    } else {
      const area = el("textarea");
      if (q.type === "predict") {
        area.className = "answer-short";
        area.rows = 2;
      }
      area.value = q.answer || "";
      area.placeholder = "Твой ответ";
      area.oninput = () => change(area.value);
      sheet.append(area);
    }
    const steps = row();
    if (index) steps.append(btn("Назад", () => go(index - 1)));
    if (index + 1 < questions.length)
      steps.append(btn("Далее", () => go(index + 1), "primary"));
    sheet.append(steps);
    main.scrollTop = 0;
  }
  async function returnToResults(result) {
    if (!live) return;
    examCleanup();
    const info = await api("control");
    await controlView(info);
    const last = result || info.recent?.find((r) => r.id === run.id);
    if (last) popup("Результаты контроля", examResult(last));
    main.scrollTop = 0;
  }
  async function finish(action) {
    if (locked || !live) return;
    const unanswered = questions.filter((q) => !done(q)).length;
    const warning =
      action === "submit"
        ? "Сдать всю работу? Без ответа — " +
          unanswered +
          ". Изменить ответы после сдачи нельзя."
        : action === "leave"
          ? "Перевести в тренировочную работу и открыть учебник? Результат не войдёт в C."
          : "Прервать без оценки? Выданные семейства останутся раскрытыми.";
    if (!confirm(warning)) return;
    locked = true;
    sheet.inert = true;
    try {
      await save();
      const result = await api(
        prefix+"finish?action="+action,
        {},
      );
      await returnToResults(result);
      if (action === "leave") await navigate("lesson");
    } catch (e) {
      if (Date.now() + offset >= Date.parse(run.deadline))
        await returnToResults();
      else throw e;
    } finally {
      locked = false;
      sheet.inert = false;
    }
  }
  const actions = row(
    btn(
      questions.length === 1 ? "Сдать ответ" : "Сдать всю работу",
      () => finish("submit"),
      "primary",
    ),
  );
  page.append(actions);
  function unload() {
    if (live && !locked)
      fetch("/api/" + prefix + "draft", {
        method: "POST",
        keepalive: true,
        headers: {
          "X-MLTrainer": sessionToken,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(snapshot()),
      }).catch(() => {});
  }
  addEventListener("pagehide", unload);
  examCleanup = () => {
    live = false;
    clearInterval(timer);
    clearTimeout(timeout);
    removeEventListener("pagehide", unload);
    edit?.destroy();
    examCleanup = () => {};
  };
  function tick() {
    const secs = Math.max(
      0,
      Math.ceil((Date.parse(run.deadline) - Date.now() - offset) / 1000),
    );
    clock.textContent =
      "Осталось " +
      String(Math.floor(secs / 60)).padStart(2, "0") +
      ":" +
      String(secs % 60).padStart(2, "0");
    if (!secs && !locked && live) {
      sheet.inert = true;
      locked=true;
      api(prefix+"finish?action=submit",{}).catch(()=>null).then(returnToResults)
        .catch(e=>toast(e.message));
    }
  }
  show();
  timer = setInterval(tick, 500);
  tick();
}
