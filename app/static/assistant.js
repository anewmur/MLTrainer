"use strict";
const aiNames = {
  chat: "Вопрос",
  grade: "Письменный ответ",
};
const aiMoney = (x) => (x == null ? "нет данных" : "$" + Number(x).toFixed(6));
const aiBalance = (x) =>
  x == null ? "" : "Баланс OpenRouter · $" + Number(x).toFixed(2);
const aiReceipt = (info) => {
  const parts = [];
  if (info.input != null) parts.push("Ввод " + info.input);
  if (info.output != null) parts.push("вывод " + info.output + " токенов");
  if (info.cost != null) parts.push(aiMoney(info.cost));
  const b = aiBalance(info.balance);
  if (b) parts.push(b);
  return parts.join(" · ");
};
const aiContext = () =>
  practiceContext?.id || (current ? key(current) : sectionId ? "section:" + sectionId : "general");
const aiDrafts = new Map();
let aiSeq = 0;
let aiLastReceipt = null;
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
          const reason = await askReason();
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
    "Проверка ответов",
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
  if (controlNow) await controlView(await api("control"));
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
      if (
        req.item?.startsWith("livecoding:") &&
        ["hint", "error", "help", "example"].includes(req.kind)
      )
        await api("livecoding/" + req.item.slice(11) + "/help", {});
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
        if (result.warning) {
          drawAssistant();
          return popup(
            "Ответ помощника",
            el("p", result.warning, "warn"),
            el("pre", result.reply),
          );
        }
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
            (aiBalance(result.balance) ? " · " + aiBalance(result.balance) : "") +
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
  else controls.prepend(btn("Настройки", () => { modal.close(); return navigate("settings"); }));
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
    el("small", info.endpoint),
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
    aiLastReceipt = null;
    return;
  }
  const ctx = aiContext(),
    task = practiceContext || current;
  const stat = el("small", "Загрузка…");
  const feed = el("div", null, "ai-chat");
  const question = el("textarea");
  question.id = "question";
  question.placeholder = "Напиши вопрос…";
  question.value = aiDrafts.get(ctx) || "";
  question.oninput = () => aiDrafts.set(ctx, question.value);
  let sending = false;
  const send = btn("Отправить", () => sendChat(), "primary");
  const clear = btn("Очистить диалог", async () => {
    if (
      !confirm(
        "Очистить текст местного диалога? Данные у провайдера и учёт расходов сохранятся.",
      )
    )
      return;
    await api("ai/clear", { kind: "clear", item: ctx });
    drawAssistant();
  });
  function selectionForChat() {
    const parts = [];
    if (practiceContext) {
      parts.push(practiceContext.prompt + "\n" + practiceContext.text());
    } else if (task) {
      const a =
        listKey(key(task)).draft ?? JSON.parse(task.state.answer ?? "null");
      if (a != null)
        parts.push(
          "Мой ответ\n" +
            (typeof a === "string" ? a : JSON.stringify(a)).slice(0, 8000),
        );
    }
    if (selection && selection.trim())
      parts.push("Выделенный фрагмент\n" + selection.trim().slice(0, 4000));
    return parts.join("\n\n").slice(0, 12000);
  }
  async function sendChat() {
    if (sending) return;
    const text = question.value.trim();
    if (!text) return;
    sending = true;
    send.disabled = true;
    send.textContent = "Думаю…";
    stat.textContent = "Отправляю…";
    try {
      const result = await api("ai/send", {
        kind: "chat",
        item: task?.id || "",
        section: sectionId || "",
        question: text,
        selection: selectionForChat(),
        include_history: true,
      });
      if (controlNow) return;
      if (result.warning) {
        popup(
          "Ответ помощника",
          el("p", result.warning, "warn"),
          el("pre", result.reply),
        );
      }
      aiLastReceipt = {
        input: result.input,
        output: result.output,
        cost: result.cost,
        balance: result.balance,
      };
      question.value = "";
      aiDrafts.set(ctx, "");
      drawAssistant();
    } catch (e) {
      if (!controlNow)
        popup("Отправка", el("p", e.message, "warn"));
    } finally {
      sending = false;
      send.disabled = false;
      send.textContent = "Отправить";
    }
  }
  question.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      sendChat();
    }
  });
  const title = el(
    "p",
    task ? task.prompt.slice(0, 180) : getSection()?.title || "Общий вопрос",
    "ai-context",
  );
  clear.hidden = true;
  side.replaceChildren(
    row(el("h2", "Помощник"), clear),
    stat,
    title,
    feed,
    question,
    row(send),
  );
  api("ai?context=" + encodeURIComponent(ctx))
    .then((cfg) => {
      if (serial !== aiSeq || controlNow) return;
      let statText =
        (cfg.enabled ? cfg.model : "Отправка выключена") + " · " + aiSpend(cfg);
      const bal = aiBalance(cfg.balance);
      if (bal) statText += " · " + bal;
      stat.textContent = statText;
      const chats = [...(cfg.chats || [])]
        .filter((c) => c.kind !== "grade")
        .reverse();
      clear.hidden = !chats.length;
      feed.replaceChildren();
      if (!chats.length) {
        feed.append(
          el(
            "small",
            "Задай вопрос по текущей задаче. Enter — отправить, Shift+Enter — перенос строки.",
            "muted",
          ),
        );
      }
      const lastIndex = chats.length - 1;
      chats.forEach((chat, idx) => {
        feed.append(el("div", chat.question, "ai-msg user"));
        feed.append(
          el(
            "div",
            chat.reply ||
              "Нет подтверждённого ответа. Проверь расход перед повтором.",
            "ai-msg bot",
          ),
        );
        let info = {
          input: chat.input,
          output: chat.output,
          cost: chat.cost,
          balance: null,
        };
        if (idx === lastIndex) {
          if (aiLastReceipt) {
            info = {
              input: aiLastReceipt.input,
              output: aiLastReceipt.output,
              cost: aiLastReceipt.cost,
              balance: aiLastReceipt.balance,
            };
          } else {
            info.balance = cfg.balance;
          }
        }
        const receipt = aiReceipt(info);
        if (receipt) feed.append(el("small", receipt, "ai-receipt"));
      });
      aiLastReceipt = null;
      feed.scrollTop = feed.scrollHeight;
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
