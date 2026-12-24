"use strict";

/* ---------- Вкладка «Программа» ---------- */

const ROADMAP_STATUS = {
  done:        ["✅", "Пройдено"],
  in_progress: ["🟡", "В процессе"],
  not_started: ["⬜", "Не начато"],
  soon:        ["🕒", "Скоро"],
};

function domainTitleMap() {
  const map = {};
  for (const bar of (state.competency_bars || [])) map[bar.domain] = bar.title;
  return map;
}

function program() {
  const roadmap = Array.isArray(state.roadmap) ? state.roadmap : [];
  const days = course.days || [];
  const total = roadmap.length || days.length;
  const done = roadmap.filter((r) => r.status === "done").length;
  const availableFiles = days.length;

  page.append(el("h1", "Программа"));
  page.append(
    el(
      "p",
      `Пройдено ${done} из ${total} занятий · Доступно файлов: ${availableFiles}`,
      "muted",
    ),
  );

  const titles = domainTitleMap();

  if (!roadmap.length) {
    // Fallback: roadmap отсутствует в course.yaml — строим по фактическим главам.
    for (const d of days) {
      page.append(
        programCard(
          {
            chapter_id: d.id,
            order: d.order,
            title: d.title,
            planned_minutes: d.planned_minutes || d.minutes_total || 0,
            topics: [],
            contributions: {},
            status:
              d.progress === 100
                ? "done"
                : d.started
                  ? "in_progress"
                  : "not_started",
          },
          titles,
        ),
      );
    }
    return;
  }

  const sorted = [...roadmap].sort((a, b) => a.order - b.order);
  for (const r of sorted) page.append(programCard(r, titles));
}

function programCard(r, titles = {}) {
  const [icon, label] = ROADMAP_STATUS[r.status] || ROADMAP_STATUS.not_started;
  const card = box("");

  const head = row(
    el("strong", "Занятие " + r.order),
    el("span", "· " + r.title),
  );
  head.append(el("span", icon + " " + label, "status-pill status-" + r.status));
  card.append(head);

  if (r.planned_minutes)
    card.append(el("small", "Плановое время: " + r.planned_minutes + " мин", "muted"));

  if (r.topics && r.topics.length) {
    const ul = el("ul");
    for (const t of r.topics) ul.append(el("li", t));
    card.append(ul);
  }

  if (r.contributions && Object.keys(r.contributions).length) {
    const badges = row();
    for (const [did, weight] of Object.entries(r.contributions)) {
      if (!weight) continue;
      badges.append(
        el("span", `${titles[did] || did} · ${weight}% плана домена`, "domain-badge"),
      );
    }
    card.append(badges);
  }

  if (r.status === "soon") {
    card.append(el("p", "В разработке", "muted"));
  } else {
    const day = (course.days || []).find((d) => d.id === r.chapter_id);
    if (day && day.sections && day.sections.length) {
      const target = day.sections[0].id;
      card.append(btn("Открыть занятие", () => jump(target), "primary"));
    } else {
      card.append(el("p", "Занятие недоступно. Обновите главы.", "muted"));
    }
  }
  return card;
}

/* ---------- Блок «Целевые компетенции и вклад занятий» ---------- */

function competencyBlock() {
  const bars = state.competency_bars || [];
  const roadmap = state.roadmap || [];
  if (!bars.length) return;

  page.append(el("h2", "Целевые компетенции и вклад занятий"));

  let activeDay = null;      // chapter_id, выбранный чипом или сегментом
  let hoverSeg  = null;      // объект сегмента под курсором

  const chips  = el("div", null, "day-chips");
  const chart  = el("div", null, "comp-bars");
  const info   = el("div", null, "comp-info");
  info.hidden = true;

  const titles = domainTitleMap();

  const chipSummary = (cid) => {
    const r = roadmap.find((x) => x.chapter_id === cid);
    if (!r) return "";
    const parts = Object.entries(r.contributions || {})
      .filter(([, w]) => w > 0)
      .map(([d, w]) => `${titles[d] || d} · ${w}% плана домена`);
    return (
      `Занятие ${r.order} · ${r.title}` +
      (parts.length ? " · " + parts.join(" · ") : "")
    );
  };

  const segSummary = (s) =>
    `Занятие ${s.order} · ${s.weight}% плана домена · Пройдено: ${s.p_pct}% · Освоено: ${s.m_pct}%`;

  function paintInfo() {
    if (hoverSeg) {
      info.textContent = segSummary(hoverSeg);
      info.hidden = false;
    } else if (activeDay) {
      info.textContent = chipSummary(activeDay);
      info.hidden = false;
    } else {
      info.hidden = true;
      info.textContent = "";
    }
  }

  function paintHighlight() {
    for (const c of chips.children)
      c.classList.toggle("active", c.dataset.chapter === activeDay);
    for (const seg of chart.querySelectorAll(".comp-seg"))
      seg.classList.toggle("dim", !!activeDay && seg.dataset.chapter !== activeDay);
  }

  function toggleDay(cid) {
    activeDay = activeDay === cid ? null : cid;
    paintHighlight();
    paintInfo();
  }

  // Полоса чипов дней
  for (const r of [...roadmap].sort((a, b) => a.order - b.order)) {
    const chip = btn("З" + r.order, () => toggleDay(r.chapter_id));
    chip.classList.add("day-chip", "status-" + r.status);
    chip.dataset.chapter = r.chapter_id;
    chip.title = "Занятие " + r.order + " · " + r.title;
    chips.append(chip);
  }

  // Барплот: одна строка = один домен
  for (const bar of bars) {
    const rowEl = el("div", null, "comp-row");
    rowEl.append(el("div", bar.title, "comp-label"));

    const track = el("div", null, "comp-track");
    for (const seg of bar.segments) {
      if (!seg.weight) continue;
      const segEl = el("div", null, "comp-seg status-" + seg.status);
      segEl.dataset.chapter = seg.chapter_id;
      // flex: W 0 0% → ширина = W% от полосы домена
      segEl.style.flex = seg.weight + " 0 0%";

      // Слой 1 — контур (border самого segEl)
      // Слой 2 — бледная заливка шириной p_pct% от сегмента
      const pFill = el("div", null, "comp-p-fill");
      pFill.style.width = seg.p_pct + "%";
      // Слой 3 — яркая заливка шириной m_pct% от сегмента
      const mFill = el("div", null, "comp-m-fill");
      mFill.style.width = seg.m_pct + "%";
      segEl.append(pFill, mFill);

      segEl.onmouseenter = () => { hoverSeg = seg; paintInfo(); };
      segEl.onmouseleave = () => { hoverSeg = null; paintInfo(); };
      segEl.onclick = () => toggleDay(seg.chapter_id);

      track.append(segEl);
    }
    rowEl.append(track);

    const right = el("div", null, "comp-right");
    right.append(el("span", "Освоено " + bar.earned_total + "% / 100%"));
    const ck =
      bar.c > 0
        ? "C: " + bar.c + "% · K: " + (bar.k != null ? bar.k + "%" : "—")
        : "C: 0% · K: —";
    right.append(el("span", ck, "ck-badge"));
    rowEl.append(right);

    chart.append(rowEl);
  }

  page.append(chips, chart, info);
}

/* ---------- Практика (без изменений) ---------- */

function practicePanel() {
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
          new Date(item.date).toLocaleDateString("ru-RU");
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
