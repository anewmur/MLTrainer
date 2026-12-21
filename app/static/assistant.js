"use strict";
const aiNames = {
  chat: "Вопрос",
  reference: "Справка",
  explain: "Объяснение",
  hint: "Намёк",
  error: "Разбор ошибки",
  help: "Вопрос по задаче",
  example: "Другой пример",
  grade: "Письменный ответ",
};
const aiMoney = (x) => (x == null ? "нет данных" : "$" + Number(x).toFixed(6));
const aiContext = () =>
  practiceContext?.id || (current ? key(current) : sectionId ? "section:" + sectionId : "general");
const aiDrafts = new Map();
let aiSeq = 0;
function aiSpend(info) {
  return (
    "За день · " +
    aiMoney(info.spent) +
    (info.unknown ? " + без точной суммы (" + info.unknown + ")" : "") +
    (info.budget ? " / $" + info.budget : "")
  );
}
function aiFlag(text, checked = false) {
  const label = el("label", null, "ai-flag"),
    flag = input("1", "checkbox");
  flag.checked = checked;
  label.append(flag, el("span", text));
  return { label, flag };
}
function aiReviewBlock(result) {
  const body = box("Оценка по критериям", el("p", result.feedback));
  for (const c of result.items) {
    const item = el("div", null, "ai-criterion");
    item.append(
      el(
        "strong",
        (c.points != null
          ? c.points * c.fraction + " из " + c.points + " · "
          : "") + (c.status || c.id),
      ),
      el("small", c.criterion || c.id),
      el("p", c.reason),
    );
    for (const txt of c.quotes) item.append(el("pre", txt));
    body.append(item);
  }
  for (const issue of result.contradictions || [])
    body.append(el("p", issue, "warn"));
  if (result.reference)
    body.append(details("Возможный ответ", el("pre", result.reference)));
  body.append(
    el(
      "small",
      [
        result.model,
        "Рубрика " + (result.rubric_revision || "—"),
        aiMoney(result.cost),
      ]
        .filter(Boolean)
        .join(" · "),
    ),
  );
  return body;
}
async function reviewQueue() {
  const rows = await api("ai/reviews");
  const selected = new Set();
  const items = rows.map((r) => {
    const card = box(
      (r.mode === "control" ? "Контроль" : "Практика") +
        " · " +
        r.item +
        " · № " +
        r.aid,
      el("small", r.at + " UTC"),
      details("Сданный ответ", el("pre", r.answer)),
    );
    if (r.pending && rows.filter((x) => x.pending).length > 1) {
      const pick = aiFlag("Выбрать для проверки");
      pick.flag.onchange = () =>
        pick.flag.checked ? selected.add(r) : selected.delete(r);
      card.append(pick.label);
    }
    if (r.review)
      card.append(
        el(
          "strong",
          (r.dispute ? "Спорно · " : "") +
            Math.round(r.score * 100) +
            " из 100",
        ),
        aiReviewBlock(r.review),
      );
    if (r.dispute) card.append(el("p", "Основание пересмотра · " + r.dispute));
    if (r.pending)
      card.append(
        btn(
          r.dispute ? "Предпросмотр пересмотра" : "Проверить письменный ответ",
          () => aiPreview({ kind: "grade", item: r.item, attempt: r.aid }),
        ),
      );
    else
      card.append(
        btn("Оспорить", async () => {
          const reason=await askReason();
          if (reason?.trim()) {
            await api("dispute/" + r.aid, { reason });
            await syncAssessment();
            await reviewQueue();
          }
        }),
      );
    for (const old of r.previous)
      card.append(
        details(
          "Прежняя оценка · " + Math.round(old.score * 100) + " из 100",
          el("p", old.dispute),
          aiReviewBlock(old.review),
        ),
      );
    return card;
  });
  popup(
    "Письменные ответы",
    el(
      "p",
      "Проверяется только сохранённая версия. Код оценивают тесты. Устные ответы остаются для тренировки с помощником.",
    ),
    ...(rows.filter((r) => r.pending).length > 1
      ? [btn("Предпросмотр выбранных", () => batchReview([...selected]))]
      : []),
    ...(items.length
      ? items
      : [el("p", "Пока нет сданных письменных ответов.")]),
  );
}
async function syncAssessment() {
  course = await api("course");
  await refresh();
  if (active === "control") await controlView(await api("control"));
  else render();
}
async function aiPreview(req) {
  if (controlNow) return;
  const info = await api("ai/preview", req);
  if (controlNow) return;
  const grade = req.kind === "grade";
  const over =
    info.budget &&
    (info.unknown || info.cost == null || info.spent + info.cost > info.budget);
  const status = el("p", "Запрос не отправлен. Проверь текст ниже.", "muted");
  const pane = el("div", null, "ai-preview");
  const controls = row(
    btn("Скопировать запрос", async () => {
      await navigator.clipboard.writeText(
        info.messages.map((x) => x.content).join("\n\n"),
      );
      if(req.item?.startsWith("livecoding:")&&["hint","error","help","example"].includes(req.kind))await api("livecoding/"+req.item.slice(11)+"/help",{});
      toast("Текст скопирован");
    }),
  );
  const confirmSend = btn(
    grade ? "Отправить на проверку" : "Отправить",
    async () => {
      controls.replaceChildren();
      status.textContent = "Ожидаю ответ помощника…";
      try {
        const result = await api("ai/send", req);
        if (controlNow) return;
        if(result.warning) { drawAssistant();
          return popup("Ответ помощника", el("p", result.warning, "warn"), el("pre", result.reply)); }
        if (grade) await syncAssessment();
        else drawAssistant();
        if (controlNow) return;
        const receipt = el(
          "small",
          "Ввод " +
            (result.input ?? "—") +
            " · вывод " +
            (result.output ?? "—") +
            " токенов · " +
            aiMoney(result.cost) +
            " · " +
            aiSpend(result),
        );
        if (result.review)
          popup(
            "Письменный ответ",
            receipt,
            aiReviewBlock(result.review),
            btn("Все проверки и споры", reviewQueue),
          );
        else
          popup(
            "Помощник",
            receipt,
            el("div", result.reply, "ai-answer"),
            btn("Задать ещё вопрос", () => {
              modal.close();
              layout.classList.remove("no-right");
              const question = $("#question");
              if (question) {
                question.value = "";
                question.dispatchEvent(new Event("input"));
                question.focus();
              }
            }),
          );
      } catch (e) {
        if (!controlNow)
          popup(
            "Отправка",
            el("p", e.message, "warn"),
            el(
              "small",
              "Автоматического повтора нет. Для нового запроса открой предпросмотр заново.",
            ),
          );
        drawAssistant();
      }
    },
    "primary",
  );
  if (info.enabled && !over) controls.prepend(confirmSend);
  else controls.prepend(btn("Настройки",()=>{modal.close();return navigate("settings")}));
  pane.append(
    el(
      "strong",
      info.model +
        " · " +
        info.bytes +
        " байт · до " +
        info.payload.max_tokens +
        " токенов ответа",
    ),
    el("small",info.endpoint),
    el("p", "Оценка с запасом · " + aiMoney(info.cost) + " · " + aiSpend(info)),
    el(
      "p",
      grade
        ? "Диалог помощника не передаётся. Проверяется исходная сдача № " +
            req.attempt +
            "."
        : info.factor === 1
          ? "Самостоятельность не меняется."
          : "До сдачи коэффициент самостоятельности станет не выше " +
            info.factor.toLocaleString("ru-RU") +
            ".",
    ),
    el("pre", info.messages[1].content),
    details(
      "Инструкция модели и параметры",
      el(
        "pre",
        JSON.stringify(
          { ...info.payload, messages: [info.messages[0]] },
          null,
          2,
        ),
      ),
    ),
    status,
  );
  if (!info.enabled || over)
    pane.append(
      el(
        "p",
        over
          ? "Невозможно подтвердить дневной лимит. Проверь тариф и расход."
          : "Отправка выключена. Доступны просмотр и копирование.",
        "warn",
      ),
    );
  popup(aiNames[req.kind] || "Запрос", pane, controls);
}
function drawAssistant() {
  const serial = ++aiSeq;
  const side = $("#side");
  if (controlNow) {
    side.replaceChildren();
    return;
  }
  const ctx = aiContext(),
    task = practiceContext || current;
  const question = el("textarea");
  question.id = "question";
  question.placeholder = "Задай вопрос или выдели фрагмент…";
  question.value = aiDrafts.get(ctx) || "";
  question.oninput = () => aiDrafts.set(ctx, question.value);
  const stat = el("small", "Локальный предпросмотр");
  const history = el("div", null, "ai-history");
  const include = aiFlag("Добавить три последние реплики", false);
  const attach = aiFlag("Добавить мой текущий ответ", false);
  const ask = (kind) => {
    const defaults = {
      hint: "Дай один намёк.",
      explain: "Объясни этот фрагмент на примере.",
      error: "В чём моя ошибка?",
      example: "Приведи другой пример.",
      help: "Объясни подход.",
    };
    let selected = selection || (!task ? [...page.querySelectorAll("article")].map(x=>x.innerText).join("\n").slice(0,6000) : "");
    if (kind === "explain" && !selected.trim())
      throw Error("Сначала выдели фрагмент учебника.");
    if(practiceContext)selected=task.prompt+"\n"+task.text();
    else if (attach.flag.checked && task && kind !== "reference") {
      const a =
        listKey(key(task)).draft ?? JSON.parse(task.state.answer ?? "null");
      if (a != null)
        selected +=
          "\nМой ответ\n" +
          (typeof a === "string" ? a : JSON.stringify(a)).slice(0, 8000);
    }
    return aiPreview({
      kind,
      item: task?.id || "",
      section: sectionId || "",
      question: question.value.trim() || defaults[kind] || "",
      selection: selected,
      include_history: include.flag.checked,
    });
  };
  const title = el(
    "p",
    task ? task.prompt.slice(0, 180) : getSection()?.title || "Общий вопрос",
    "ai-context",
  );
  const actions = row(btn("Справка", () => ask("reference"), "primary"));
  if (task)
    actions.append(
      btn("Намёк", () => ask("hint")),
      btn("Ошибка", () => ask("error")),
      btn("Другой пример", () => ask("example")),
      btn("По задаче", () => ask("help")),
    );
  else
    actions.prepend(
      btn("Спросить", () => ask("chat")),
      btn("Объяснить выделение", () => ask("explain")),
    );
  side.replaceChildren(
    el("h2","Помощник"),
    stat,
    title,
    question,
    actions,
    el(
      "small",
      "Справка передаёт только вопрос. Сначала откроется предпросмотр.",
    ),
    include.label,
  );
  if (task && !practiceContext) {
    const strength = select([
      ["75", "Намёк · 0,75"],
      ["50", "Ошибка · 0,50"],
      ["25", "Подход · 0,25"],
      ["0", "Решение · 0"],
    ]);
    side.append(
      attach.label,
      details(
        "Справка раскрыла решение?",
        strength,
        btn("Учесть помощь", async () => {
          await api("ai/mark/" + task.id + "/" + strength.value, {});
          toast("Уровень учтён для следующей сдачи.");
        }),
      ),
      btn("К теории раздела", () => {
        current = null;
        selection = "";
        drawAssistant();
      }),
    );
  }
  side.append(btn("Письменные ответы", reviewQueue), history);
  api("ai?context=" + encodeURIComponent(ctx))
    .then((cfg) => {
      if (serial !== aiSeq || controlNow) return;
      stat.textContent =
        (cfg.enabled ? cfg.model : "Отправка выключена") + " · " + aiSpend(cfg);
      if (cfg.chats.length)
        history.append(
          row(
            el("h3", "Диалог"),
            btn("Очистить", async () => {
              if (
                !confirm(
                  "Очистить текст местного диалога? Данные у провайдера и учёт расходов сохранятся.",
                )
              )
                return;
              await api("ai/clear", { kind: "clear", item: ctx });
              drawAssistant();
            }),
          ),
        );
      for (const chat of cfg.chats)
        history.append(
          box(
            aiNames[chat.kind],
            el("strong", chat.question),
            el(
              "div",
              chat.reply ||
                "Нет подтверждённого ответа. Проверь расход перед повтором.",
              "ai-answer",
            ),
            el(
              "small",
              (chat.input ?? "—") +
                " / " +
                (chat.output ?? "—") +
                " токенов · " +
                aiMoney(chat.cost),
            ),
          ),
        );
    })
    .catch((e) => (stat.textContent = e.message));
}
async function batchReview(rows) {
  if (!rows.length || rows.length > 10)
    throw Error("Выберите от одного до десяти ответов.");
  const jobs = [];
  for (const r of rows) {
    const req = { kind: "grade", item: r.item, attempt: r.aid };
    const info = await api("ai/preview", req);
    jobs.push({ info, req });
  }
  if (controlNow) return;
  const cost = jobs.some((j) => j.info.cost == null)
    ? null
    : jobs.reduce((v, j) => v + j.info.cost, 0);
  const config = jobs[0].info;
  const enabled =
    config.enabled &&
    !(
      config.budget &&
      (config.unknown || cost == null || cost + config.spent > config.budget)
    );
  const output = el("div");
  const send = btn(
    "Отправить выбранные · " + jobs.length,
    async () => {
      send.remove();
      for (const { req } of jobs) {
        if (controlNow || !modal.open) break;
        try {
          const result = await api("ai/send", req);
          if (result.warning) {
            output.append(el("p", result.warning, "warn"), el("pre", result.reply));
            continue;
          }
          output.append(
            el(
              "p",
              "№ " + req.attempt + " · проверено · " + aiMoney(result.cost),
            ),
          );
        } catch (e) {
          output.append(
            el(
              "p",
              "№ " +
                req.attempt +
                " · " +
                e.message +
                " Остальные запросы остановлены.",
              "warn",
            ),
          );
          break;
        }
      }
      if (!controlNow) await syncAssessment();
    },
    "primary",
  );
  popup(
    "Проверка выбранных ответов",
    el(
      "p",
      "Запросов · " +
        jobs.length +
        " · суммарная оценка " +
        aiMoney(cost) +
        ". Закрытие окна остановит очередь после текущего запроса.",
    ),
    ...jobs.map((j) =>
      details(
        "№ " +
          j.req.attempt +
          " · " +
          j.info.model +
          " · " +
          j.info.bytes +
          " байт · " +
          aiMoney(j.info.cost),
        el("pre", JSON.stringify(j.info.payload, null, 2)),
      ),
    ),
    enabled
      ? send
      : el("p", "Отправка выключена или недостаточен лимит.", "warn"),
    output,
  );
}
