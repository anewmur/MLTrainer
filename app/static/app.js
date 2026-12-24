function appendInline(target, text) {
  const segs = String(text ?? "").split(/`([^`\r\n]+)`/g);
  for (let j = 0; j < segs.length; j++) {
    if (j % 2 === 1) target.append(el("code", segs[j], "prompt-inline"));
    else if (segs[j]) target.append(document.createTextNode(segs[j]));
  }
}
function parseMdRow(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
}
function isMdTableSep(line) {
  return /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$/.test(line);
}
const SQL_MULTI_KW = [
  "LEFT OUTER JOIN", "RIGHT OUTER JOIN", "FULL OUTER JOIN",
  "INSERT INTO", "ON CONFLICT", "DO UPDATE", "DO NOTHING",
  "GROUP BY", "ORDER BY", "PARTITION BY", "DELETE FROM",
  "PRIMARY KEY", "LEFT JOIN", "RIGHT JOIN", "INNER JOIN",
  "FULL JOIN", "CROSS JOIN", "IS NOT", "NOT NULL", "UNION ALL",
];
const SQL_SINGLE_KW = new Set([
  "BEGIN", "COMMIT", "ROLLBACK", "EXCLUDED",
  "SELECT", "FROM", "WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "FULL", "CROSS",
  "ON", "WITH", "AS", "HAVING", "LIMIT", "OFFSET",
  "CASE", "WHEN", "THEN", "ELSE", "END", "NULL", "IS", "NOT", "AND", "OR", "IN", "EXISTS",
  "DISTINCT", "UNION", "ALL", "CREATE", "TABLE", "UNIQUE", "VALUES", "UPDATE", "SET", "INTO",
  "ASC", "DESC", "OVER", "WINDOW", "FILTER", "DEFAULT", "TRUE", "FALSE", "RETURNING",
  "INSERT", "DELETE", "CONFLICT", "DO", "GROUP", "ORDER", "PARTITION", "BY", "PRIMARY", "KEY",
]);
const SQL_FN = new Set([
  "CAST", "COALESCE", "ROW_NUMBER", "RANK", "DENSE_RANK", "LAG", "LEAD",
  "SUM", "COUNT", "AVG", "MIN", "MAX",
]);
const SQL_TOKEN_RE = new RegExp(
  "(--[^\\r\\n]*)" +
  "|(\\/\\*[\\s\\S]*?\\*\\/)" +
  "|('(?:''|[^'])*')" +
  "|(?<![A-Za-z0-9_])(" + SQL_MULTI_KW.map((k) => k.replace(/ /g, "\\s+")).join("|") + ")(?![A-Za-z0-9_])" +
  "|(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)(?![A-Za-z0-9_])" +
  "|(?<![A-Za-z0-9_])(\\d+(?:\\.\\d+)?)(?![A-Za-z0-9_])",
  "gi"
);
function highlightSql(code) {
  if (!code || code.dataset.hl === "1") return;
  const src = code.textContent || "";
  const frag = document.createDocumentFragment();
  SQL_TOKEN_RE.lastIndex = 0;
  let last = 0;
  let m;
  while ((m = SQL_TOKEN_RE.exec(src)) !== null) {
    if (m.index > last) frag.append(document.createTextNode(src.slice(last, m.index)));
    const tok = m[0];
    if (m[1] || m[2]) frag.append(el("span", tok, "sql-com"));
    else if (m[3]) frag.append(el("span", tok, "sql-str"));
    else if (m[4]) frag.append(el("span", tok, "sql-kw"));
    else if (m[5]) {
      const upper = tok.toUpperCase();
      if (SQL_FN.has(upper)) frag.append(el("span", tok, "sql-fn"));
      else if (SQL_SINGLE_KW.has(upper)) frag.append(el("span", tok, "sql-kw"));
      else frag.append(document.createTextNode(tok));
    } else if (m[6]) frag.append(el("span", tok, "sql-num"));
    else frag.append(document.createTextNode(tok));
    last = SQL_TOKEN_RE.lastIndex;
  }
  if (last < src.length) frag.append(document.createTextNode(src.slice(last)));
  code.replaceChildren(frag);
  code.dataset.hl = "1";
}
function highlightCodeBlocks(container) {
  if (!container) return;
  for (const code of container.querySelectorAll("pre > code")) {
    const pre = code.parentElement;
    const match = (code.className || "").match(/\blanguage-([a-zA-Z0-9_-]+)\b/);
    const lang = match ? match[1].toLowerCase() : (pre?.dataset.lang || "").toLowerCase();
    if (lang && pre && !pre.dataset.lang) pre.dataset.lang = lang;
    if (lang === "sql") highlightSql(code);
  }
}
function renderPrompt(text) {
  const wrap = el("div", null, "prompt");
  const raw = String(text ?? "");
  const fenceRe = /```([a-zA-Z0-9_-]+)?[ \t]*\r?\n?([\s\S]*?)```/g;
  const parts = [];
  let fLast = 0;
  let fm;
  while ((fm = fenceRe.exec(raw)) !== null) {
    parts.push({ type: "text", val: raw.slice(fLast, fm.index) });
    parts.push({ type: "code", lang: (fm[1] || "").toLowerCase(), val: fm[2] });
    fLast = fenceRe.lastIndex;
  }
  parts.push({ type: "text", val: raw.slice(fLast) });
  for (let i = 0; i < parts.length; i++) {
    const seg = parts[i];
    const part = seg.val;
    if (seg.type === "code") {
      const pre = el("pre", null, "prompt-code");
      const code = el("code", part.replace(/^\r?\n|\r?\n$/g, ""));
      if (seg.lang) {
        pre.dataset.lang = seg.lang;
        code.className = "language-" + seg.lang;
      }
      pre.append(code);
      if (seg.lang === "sql") highlightSql(code);
      wrap.append(pre);
    } else if (part) {
      const lines = part.split(/\r?\n/);
      let buf = [];
      const flushBuf = () => {
        const txt = buf.join("\n").trim();
        buf = [];
        if (!txt) return;
        const p = el("p", null, "prompt-text");
        appendInline(p, txt);
        wrap.append(p);
      };
      for (let k = 0; k < lines.length; k++) {
        if (k + 1 < lines.length && lines[k].includes("|") && isMdTableSep(lines[k + 1])) {
          flushBuf();
          const headCells = parseMdRow(lines[k]);
          const bodyRows = [];
          k += 2;
          while (k < lines.length && lines[k].includes("|") && lines[k].trim() !== "") {
            bodyRows.push(parseMdRow(lines[k]));
            k++;
          }
          k--;
          const tbl = el("table");
          const thead = el("thead");
          const htr = el("tr");
          for (const c of headCells) {
            const th = el("th");
            appendInline(th, c);
            htr.append(th);
          }
          thead.append(htr);
          const tbody = el("tbody");
          for (const r of bodyRows) {
            const tr = el("tr");
            for (const c of r) {
              const td = el("td");
              appendInline(td, c);
              tr.append(td);
            }
            tbody.append(tr);
          }
          tbl.append(thead, tbody);
          wrap.append(tbl);
        } else {
          buf.push(lines[k]);
        }
      }
      flushBuf();
    }
  }
  return wrap;
}
"use strict";
const sessionToken = document.querySelector('meta[name="ml-session"]').content;
const $ = (s) => document.querySelector(s),
  root = document.documentElement,
  page = $("#page"),
  layout = $("#layout"),
  main = $("#main"),
  modal = $("#modal");
const el = (tag, text, cls) => {
  const a = document.createElement(tag);
  if (text != null) a.textContent = text;
  if (cls) a.className = cls;
  return a;
};
const row = (...items) => {
  const r = el("div", null, "row");
  r.append(...items);
  return r;
};
let timeout;
function toast(message) {
  const t = $("#toast");
  t.hidden = false;
  t.textContent = message;
  clearTimeout(timeout);
  timeout = setTimeout(() => (t.hidden = true), 5500);
}
async function api(url, body, keepalive = false) {
  const res = await fetch(
    "/api/" + url,
    body === undefined
      ? { cache: "no-store" }
      : {
          method: "POST",
          keepalive,
          headers: {
            "X-MLTrainer": sessionToken,
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
        },
  );
  if (!res.headers.get("content-type")?.includes("json"))
    throw Error("Сервер вернул HTTP " + res.status + ". Проверьте журнал MLTrainer.");
  const obj = await res.json();
  if (!res.ok)
    throw Error(
      typeof obj.detail === "string"
        ? obj.detail
        : "Проверьте поля и формат данных",
    );
  return obj;
}
function btn(label, fn, cls = "") {
  const a = el("button", label, cls);
  a.type = "button";
  a.onclick = async (e) => {
    a.disabled = true;
    try {
      await fn(e);
    } catch (err) {
      if (modal.open) modal.append(el("p", err.message, "warn"));
      else toast(err.message);
    } finally {
      a.disabled = false;
    }
  };
  return a;
}
function details(label, ...nodes) {
  const d = el("details");
  d.append(el("summary", label), ...nodes);
  return d;
}
function box(title, ...nodes) {
  const b = el("div", null, "card");
  if (title) b.append(el("h3", title));
  b.append(...nodes);
  return b;
}
function input(value = "", type = "text") {
  const e = el("input");
  e.type = type;
  e.value = value;
  return e;
}
function select(items, value) {
  const s = el("select");
  for (const [v, t] of items) s.add(new Option(t, v));
  if (value != null) s.value = value;
  return s;
}
function field(name, child) {
  const label = el("label", name);
  label.append(child);
  return label;
}
function popup(title, ...nodes) {
  modal.replaceChildren(
    row(
      el("h2", title),
      btn("Закрыть", () => modal.close()),
    ),
    ...nodes,
  );
  if (!modal.open) modal.showModal();
}
function download(filename, content) {
  const a = el("a");
  a.href = URL.createObjectURL(new Blob([content]));
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function table(head, rows) {
  const t = el("table");
  [head, ...rows].forEach((cells, i) => {
    const tr = el("tr");
    for (const value of cells) tr.append(el(i ? "td" : "th", value ?? "—"));
    t.append(tr);
  });
  return t;
}
function bar(n) {
  const p = el("progress");
  p.max = 100;
  p.value = n || 0;
  return p;
}
const labels = {
  project: "Проект",
  single:"Выбор ответа",
  multi: "Несколько вариантов",
  code: "Практика Python",
  predict: "Прогноз вывода",
  review: "Ревью кода",
  written: "Письменный ответ",
  oral: "Самопроверка",
};
const pages = {
  lesson: "Занятие",
  program: "Программа",
  control: "Контроль",
  stats: "Прогресс",
  settings:"Настройки",
};
let course,
  state,
  sectionId = localStorage.section,
  active = "lesson",
  current = null,
  controlNow = false,
  paused = false;
let editors = [],
  pending = new Map(),
  notes = {},
  lastMove = Date.now(),
  elapsed = 0;
const today = () => new Date().toLocaleDateString("sv-SE");
const secondsToText = (n) =>
  Math.floor(n / 60) + " мин " + Math.floor(n % 60) + " с";
const getSection = () =>
  course.days.flatMap((d) => d.sections).find((s) => s.id === sectionId);
const key = (t) => t.id + "@" + t.revision;
const taskNames = () =>
  course.days.flatMap((d) =>
    d.sections.flatMap((s) =>
      s.blocks.flatMap((b) => (b.tasks || []).map((t) => ({ t, s }))),
    ),
  );
const listKey = (k) => notes[k] || (notes[k] = {});
const writing = new Map();
const draftPrefix = () => "draft:" + state.profile_id + ":";
function saveNote(k, patch) {
  Object.assign(listKey(k), patch);
  const payload = JSON.stringify(notes[k]);
  try {
    localStorage[draftPrefix() + k] = payload;
  } catch {
    toast("Сохраняю черновик только в локальную базу.");
  }
  if (!pending.has(k))
    pending.set(
      k,
      setTimeout(() => sync(k).catch((e) => toast(e.message)), 350),
    );
}
async function sync(k) {
  clearTimeout(pending.get(k));
  pending.delete(k);
  const payload = JSON.stringify(notes[k]),
    cache = draftPrefix() + k;
  const job = (writing.get(k) || Promise.resolve())
    .catch(() => {})
    .then(() => api("note/" + k, JSON.parse(payload)));
  writing.set(k, job);
  try {
    await job;
    if (localStorage[cache] === payload) localStorage.removeItem(cache);
  } finally {
    if (writing.get(k) === job) writing.delete(k);
  }
}
async function flushNotes() {
  await Promise.all([...writing.values(), ...[...pending.keys()].map(sync)]);
}
addEventListener("pagehide", () => {
  for (const k of new Set([...pending.keys(), ...writing.keys()])) {
    const body = JSON.stringify(notes[k]);
    if (new Blob([body]).size < 58000)
      fetch("/api/note/" + k, {
        method: "POST",
        body,
        headers: {
          "X-MLTrainer": sessionToken,
          "Content-Type": "application/json",
        },
        keepalive: true,
      }).catch(() => {});
  }
});
let aiReady = false;
async function refresh() {
  await flushNotes();
  state = await api("study");
  notes = state.notes;
  try {
    const cfg = await api("ai");
    aiReady = !!(cfg && cfg.enabled && String(cfg.endpoint || "").trim() && String(cfg.grader_model || cfg.model || "").trim());
  } catch {
    aiReady = false;
  }
  const prefix = draftPrefix();
  for (const name of Object.keys(localStorage))
    if (name.startsWith(prefix)) {
      const k = name.slice(prefix.length);
      try {
        const serverRecheck = notes[k]?.predict_recheck;
        notes[k] = JSON.parse(localStorage[name]);
        if (serverRecheck) notes[k].predict_recheck = serverRecheck;
        saveNote(k, {});
      } catch {
        toast("Не удалось восстановить локальный черновик.");
      }
    }
}
function togglePanel(cls) {
  layout.classList.toggle(cls);
}
$("#navToggle").onclick = () => togglePanel("no-left");
$("#rightToggle").onclick = () => togglePanel("no-right");
if (innerWidth < 1280) layout.classList.add("no-right");

for (const [side, min] of [
  ["left", 210],
  ["right", 260],
]) {
  const grip = $("#" + side + "Grip");
  if (localStorage[side])
    layout.style.setProperty("--" + side, localStorage[side]);
  if (!grip) continue;
  grip.onpointerdown = (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    root.classList.add("resizing");
    try { grip.setPointerCapture(e.pointerId); } catch {}
    const onMove = (ev) => {
      const maxW = Math.max(min, innerWidth * 0.45);
      const raw = side === "left" ? ev.clientX : innerWidth - ev.clientX;
      const width = Math.min(maxW, Math.max(min, raw)) + "px";
      layout.style.setProperty("--" + side, width);
      localStorage[side] = width;
    };
    const onStop = () => {
      root.classList.remove("resizing");
      removeEventListener("pointermove", onMove);
      removeEventListener("pointerup", onStop);
      removeEventListener("pointercancel", onStop);
      grip.onlostpointercapture = null;
    };
    addEventListener("pointermove", onMove);
    addEventListener("pointerup", onStop);
    addEventListener("pointercancel", onStop);
    grip.onlostpointercapture = onStop;
  };
  grip.ondblclick = () => {
    layout.style.removeProperty("--" + side);
    localStorage.removeItem(side);
  };
}
root.classList.toggle("dark", localStorage.theme === "dark");
function switchTheme() {
  localStorage.theme = root.classList.toggle("dark") ? "dark" : "light";
};
let clockDay = today(),
  clockPrefix,
  reading = null,
  deciding = false,
  totals = {};
let calendarStart = 0,
  calendarWarned = false;
function beginDay() {
  const name = "dayStart:" + clockPrefix + clockDay;
  calendarStart = Number(localStorage.getItem(name)) || Date.now();
  localStorage.setItem(name, String(calendarStart));
  calendarWarned = false;
}
function calendarStep() {
  const age = Math.max(0, Math.floor((Date.now() - calendarStart) / 1000));
  const remain = Math.max(0, 21600 - age);
  $("#timer").title =
    "Прошло с начала дня занятий — " +
    secondsToText(age) +
    ". До шестичасовой границы — " +
    secondsToText(remain) +
    ". Нажми для паузы или продолжения.";
  if (
    !remain &&
    !calendarWarned &&
    !document.hidden &&
    document.hasFocus() &&
    !controlNow
  ) {
    calendarWarned = true;
    toast(
      "Прошло шесть часов с начала занятия. Можно закончить и вернуться к черновику позже.",
    );
  }
}
const taskSeconds = {};
function storeTick(name, payload) {
  try {
    localStorage.setItem(clockPrefix + name, JSON.stringify(payload));
  } catch {
    toast("Очередь таймера не сохранена. Проверьте место в браузере.");
  }
}
async function postTick(t) {
  try {
    const r = await fetch("/api/clock", {
      method: "POST",
      keepalive: true,
      headers: {
        "Content-Type": "application/json",
        "X-MLTrainer": sessionToken,
      },
      body: JSON.stringify(t),
    });
    if (r.ok) localStorage.removeItem(clockPrefix + t.id);
  } catch {
    /* Replay the same id on the next launch. */
  }
}
function tickFlush() {
  if (!reading || deciding) return;
  const item = reading;
  reading = null;
  storeTick(item.id, item);
  localStorage.removeItem(clockPrefix + "pending");
  if (item.issue)
    taskSeconds[item.issue] = (taskSeconds[item.issue] || 0) + item.seconds;
  totals[item.day] = (totals[item.day] || 0) + item.seconds;
  if (clockDay === item.day) {
    const previous = elapsed;
    elapsed = totals[clockDay];
    if (previous < 18000 && elapsed >= 18000 && !controlNow)
      toast(
        "Пять часов активных занятий. Можно закончить или использовать оставшийся резерв.",
      );
  }
  return postTick(item);
}
function paintClock() {
  $("#timer").textContent =
    (paused ? "▶ " : "Ⅱ ") +
    secondsToText(
      elapsed +
        (reading && !deciding && reading.day === clockDay
          ? reading.seconds
          : 0),
    );
}
function decideReading() {
  if (!reading || deciding) return;
  deciding = paused = true;
  storeTick("pending", reading);
  const panel = box(
    "Учесть время без действий?",
    el("p", secondsToText(reading.seconds) + " · " + reading.day),
  );
  panel.id = "readingDecision";
  function resolve(include) {
    panel.remove();
    deciding = false;
    if (include) tickFlush();
    else {
      reading = null;
      localStorage.removeItem(clockPrefix + "pending");
    }
    paused = false;
    lastMove = Date.now();
    paintClock();
  }
  panel.append(
    row(
      btn("Учесть как чтение", () => resolve(true), "primary"),
      btn("Исключить", () => resolve(false)),
    ),
  );
  document.body.append(panel);
  paintClock();
}
async function initClock() {
  const initial = await api("clock");
  clockPrefix = "clock:" + initial.profile + ":";
  const retry = Object.keys(localStorage).filter(
    (k) => k.startsWith(clockPrefix) && !k.endsWith(":pending"),
  );
  await Promise.all(retry.map((k) => postTick(JSON.parse(localStorage[k]))));
  totals = (retry.length ? await api("clock") : initial).totals;
  clockDay = today();
  beginDay();
  elapsed = totals[clockDay] || 0;
  reading = JSON.parse(localStorage[clockPrefix + "pending"] || "null");
  if (reading) decideReading();
  lastMove = Date.now();
  paintClock();
}
function activity() {
  if (deciding) return;
  if (reading && Date.now() - lastMove >= 300000) {
    decideReading();
    return;
  }
  tickFlush();
  lastMove = Date.now();
}
for (const event of ["pointerdown", "keydown", "wheel"])
  document.addEventListener(event, activity, true);
addEventListener("pagehide", activity);
addEventListener("blur", activity);
addEventListener("focus", () => {
  lastMove = Date.now();
});
$("#timer").onclick = () => {
  if (deciding) return;
  paused = !paused;
  tickFlush();
  lastMove = Date.now();
  paintClock();
};
function clockStep() {
  if (!clockPrefix) return;
  if (clockDay !== today()) {
    tickFlush();
    clockDay = today();
    beginDay();
    elapsed = totals[clockDay] || 0;
  }
  calendarStep();
  if (
    !paused &&
    !document.hidden &&
    document.hasFocus() &&
    (active === "lesson" && sectionId) || controlNow
  ) {
    const category = controlNow ? "Контроль" : getSection()?.part==="live" ? "Livecoding" :
      practiceContext?.id.startsWith("lab:") ? "Стенды" : current ? "Практика" : "Теория";
    const section = sectionId || "control";
    if (
      reading &&
      (reading.section !== section || reading.category !== category)
    )
      tickFlush();
    reading ??= {
      id: crypto.randomUUID(),
      seconds: 0,
      section,
      day: clockDay,
      category,
      issue: active === "lesson" ? current?.issue_id : null,
    };
    reading.seconds++;
    if (reading.seconds >= 300 || Date.now() - lastMove >= 300000)
      decideReading();
    else if (reading.seconds % 15 === 0) storeTick("pending", reading);
  }
  paintClock();
}
setInterval(clockStep, 1000);
async function ensureDay(id) {
  const d = course.days.find((day) => day.sections.some((s) => s.id === id));
  if (!d) throw Error("Раздел недоступен. Обнови главы.");
  if (!d.started || d.id!==openedDay) {
    if (document.body.hasAttribute("data-opening"))
      throw Error("Открываю другое занятие…");
    document.body.setAttribute("data-opening", id);
    layout.inert = true;
    $("#menu").inert = true;
    page.setAttribute("aria-busy", "true");
    try {
      await flushNotes();
      course = await api("day/open?section=" + encodeURIComponent(id), {});
      openedDay=d.id;
      syncLivePlan(d.id).catch(() => {});
    } finally {
      layout.inert = false;
      $("#menu").inert = false;
      page.removeAttribute("aria-busy");
      document.body.removeAttribute("data-opening");
    }
  }
}
async function jump(id, item) {
  if (controlNow) return;
  await ensureDay(id);
  tickFlush();
  resetTrail();
  selection = "";
  sectionId = id;
  localStorage.section = id;
  current = null;
  active = "lesson";
  render();
  main.scrollTop = 0;
  if (item)
    document.getElementById("task-" + item)?.scrollIntoView({ block: "start" });
  if (innerWidth < 980) layout.classList.add("no-right");
}
let searchTimer;
$("#search").oninput = () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(toc, 175);
};
let rememberedScroll = Number(localStorage["scroll:" + sectionId] || 0);
main.addEventListener("scroll", () => {
  if (active === "lesson" && sectionId)
    localStorage["scroll:" + sectionId] = main.scrollTop;
});
async function reloadCourse(){
  try {
    await flushNotes(); const candidate=await api("reload",{});
    if (candidate.control_active) throw Error("Сначала заверши контроль.");
    course = candidate;
    await refresh();
    await jump(getSection()?.id ?? course.days[0].sections[0].id);
    toast("Главы обновлены");
  } catch (e) {
    toast(e.message);
  }
};
function menu() {
  $("#menu").replaceChildren(
    ...Object.entries(pages)
      .filter(()=>!controlNow)
      .map(([id, t]) => {
        const due = id === "control" && course?.due ? course.due : 0;
        const label = due ? t + " (" + due + ")" : t;
        const cls = [id === active ? "active" : "", due ? "warn" : ""].filter(Boolean).join(" ");
        return btn(label, () => navigate(id), cls);
      }),
  );
  for(const id of ["#navToggle","#report","#rightToggle"])
    $(id).hidden = controlNow;
}
async function navigate(id) {
  if (controlNow) return;
  if (id === "lesson" || id === "control") {if (id === "lesson") await ensureDay(sectionId);course=await api("course");}
  tickFlush();
  current = null;
  active = id;
  main.scrollTop=0;
  selection="";
  await refresh();
  render();
}
function render() {
  liveCleanup(); practiceContext=null;
  shownObserver.disconnect();
  const previousScroll = main.scrollTop;
  for (const ed of editors) ed.destroy();
  editors = [];
  toc();
  menu();
  page.replaceChildren();
  if (active === "lesson") lesson();
  if (active === "program") program();
  if (active === "control") controlTab();
  if (active === "stats") stats();
  if(active==="settings") settingsPage().catch(e=>toast(e.message));
  if (!controlNow) drawAssistant();
  main.scrollTop = previousScroll;
}
function lesson() {
  const section = getSection();
  if (!section) return;
  const day = currentDay();
  if (day.skills) {
    if(section.part==="live") {livePage().catch(e=>toast(e.message));return;}
    routeBar(day,section);
    if(section.part==="review") reviewSection();
    if(section.part==="final") finalReviewBlock();
    if(section.blocks.some(b=>b.kind==="text") && section.blocks.some(b=>b.kind==="slot"))
      page.append(btn("Сразу к практике ↓",()=>page.querySelector("[data-variant]")?.scrollIntoView()));
  } else page.append(el("h1",section.title));
  for (const b of section.blocks) {
    if(b.kind==="lab"){workshopPage(b.lab).catch(e=>toast(e.message));continue;}
    if (b.hidden) continue;
    if (b.kind !== "slot") {
      page.append(theory(b, section));
      continue;
    }
    const marker = el("div");
    marker.id = "b-" + b.id;
    page.append(marker);
    if (b.pool !== "practice") {
      page.append(
        box(
          b.pool === "learn" ? "Диагностика" : "Контроль",
          el("small", b.completed + " из " + b.quota),
          btn("Открыть проверку", () => {
            return startExam(1);
          }),
        ),
      );
      continue;
    }
    if (!b.tasks.length)
      page.append(el("p", "В банке нет доступной задачи для этого блока."));
    for (const task of b.tasks) page.append(card(task));
    if (b.tasks.length && !b.extra && !b.fixed)
      page.append(
        el(
          "small",
          "Выполнено " +
            b.completed +
            " из " +
            b.quota +
            " · семейств " +
            b.size +
            " · в резерве " +
            (b.remaining ?? 0),
        ),
        btn("Ещё задача на этот навык", async () => {
          course = await api("next/" + b.id, {});
          render();
        }),
      );
  }
  if(section.part==="final")page.append(btn("Отчёт за занятие",dayReport));
  nextSection();
  renderMathInElement(page, {
    throwOnError: false,
    delimiters: [
      { left: "$$", right: "$$", display: true },
      { left: "$", right: "$", display: false },
    ],
  });
  highlightCodeBlocks(page);
}
function choice(task, answer, onChange) {
  const list = el("div");
  for (const op of task.options) {
    const option = el("label", null, "option"),
      mark = input(op.id, task.type === "single" ? "radio" : "checkbox");
    mark.name = task.id;
    mark.checked = Array.isArray(answer) && answer.includes(op.id);
    mark.onchange = () =>
      onChange([...list.querySelectorAll("input:checked")].map((e) => e.value));
    const span = el("span"); if (String(op.text ?? "").includes("```")) span.append(renderPrompt(op.text)); else appendInline(span, op.text); option.append(mark, span);
    list.append(option);
  }
  return list;
}
function sqlRun(query, fixtures) {
  return new Promise((resolve, reject) => {
    const worker = new Worker("/static/sql-worker.js");
    function end(msg, data) {
      clearTimeout(timer);
      worker.terminate();
      if (msg) reject(Error(msg));
      else resolve(data);
    }
    const timer = setTimeout(() => end("Истекло время выполнения SQL"), 6000);
    worker.onmessage = (e) => end(e.data.error, e.data.sets);
    worker.onerror = (e) => end(e.message || "Ошибка запуска SQLite");
    worker.postMessage({ query, fixtures });
  });
}
const seenCards = new Set();
const shownObserver = new IntersectionObserver(
  (entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting || controlNow || !entry.target.isConnected)
        continue;
      const { issue, variant } = entry.target.dataset;
      if (seenCards.has(issue)) continue;
      seenCards.add(issue);
      api("variants/" + variant + "/" + issue + "/shown", {}).catch(() =>
        seenCards.delete(issue),
      );
    }
  },
  { root: main },
);
function card(t) {
  const coding = ["code", "project"].includes(t.type),
    isSQL = t.project?.sql.length > 0;
  let files;
  const k = key(t),
    n = listKey(k),
    saved = JSON.parse(t.state.answer ?? "null");
  let answer = n.draft ?? saved ?? (coding ? t.starter : "");
  const badge=el("small", t.type==="single"?"":t.type==="multi"?"Выберите несколько вариантов":labels[t.type]);
  const b = box("", badge, renderPrompt(t.prompt));
  b.id = "task-" + t.id;
  b.dataset.issue = t.issue_id;
  b.dataset.variant = t.id;
  shownObserver.observe(b);
  function focus() {
    if (current?.id !== t.id || practiceContext) {
      practiceContext=null;
      tickFlush();
      selection = "";
      current = t;
      drawAssistant();
      page
        .querySelectorAll(".focus")
        .forEach((e) => e.classList.remove("focus"));
      b.classList.add("focus");
    }
  }
  b.onfocusin = focus;
  b.onpointerdown = focus;
  const set = (v) => {
    answer = v;
    saveNote(k, { draft: v });
  };
  if (t.type === "review") b.append(el("pre", t.starter));
  if (t.options) b.append(choice(t, answer, set));
  else if (coding) {
    const editor = el("div");
    if (t.project) {
      files = JSON.parse(answer);
      const names = Object.keys(files);
      const picker = select(
        names.map((name) => [name, name]),
        t.project.entries[0],
      );
      b.append(row(field("Файл", picker), el("small", t.project.runtime)));
      for (const [name, value] of Object.entries(t.project.preview || {}))
        b.append(btn("Открыть · " + name, () => previewAsset(name, value)));
      if (t.project.sql.some((f) => f.allow_dml))
        b.append(
          el(
            "small",
            "Разрешена запись в копию БД. Проверка покажет результат контрольного SELECT.",
          ),
        );
      if (isSQL)
        b.append(
          btn("Структура и данные", async () => {
            const sets = await sqlRun(null, [{ ...t.project.sql[0], allow_dml: false }]);
            const views = sets.map(({name, ddl, columns, rows}) =>
              details(name, el("pre", ddl), table(columns, rows)));
            popup("Первый набор · до 100 строк на таблицу", ...views);
          }),
        );
      for (const [stage, inputs] of Object.entries(t.project.inputs))
        if (inputs.length)
          b.append(el("small", stage + " · " + inputs.join(", ")));
      let ed;
      function open() {
        if (ed) {
          ed.destroy();
          editors = editors.filter((e) => e !== ed);
        }
        const name = picker.value;
        ed = codeEditor(
          editor,
          files[name],
          (v) => {
            files[name] = v;
            set(JSON.stringify(files));
          },
          root.classList.contains("dark"),
          name.endsWith(".sql"),
        );
        editors.push(ed);
      }
      picker.onchange = open;
      open();
    } else
      editors.push(
        codeEditor(editor, answer, set, root.classList.contains("dark")),
      );
    b.append(
      btn("Развернуть редактор", (e) => {
        const on = b.classList.toggle("whole-editor");
        e.target.textContent = on ? "Свернуть редактор" : "Развернуть редактор";
      }),
      btn("Сбросить к стартовому коду", () => {
        if (answer === t.starter) {
          toast("Уже стартовый код");
          return;
        }
        if (!confirm("Сбросить черновик к стартовому коду? Текущие правки пропадут."))
          return;
        saveNote(k, { draft: t.starter });
        sync(k).catch((e) => toast(e.message));
        render();
      }),
      editor,
    );
    b.onkeydown = (e) => {
      if (e.ctrlKey && e.code === "KeyS") {
        e.preventDefault();
        sync(k)
          .then(() => toast("Черновик сохранён"))
          .catch((e) => toast(e.message));
      }
      if (e.key === "Enter" && e.ctrlKey) {
        e.preventDefault();
        e.shiftKey ? checkButton.click() : trialButton.click();
      }
    };
  } else {
    const field = el("textarea");
    if (t.type === "predict") {
      field.className = "answer-short";
      field.rows = 2;
    } else {
      field.className = "answer-editor";
    }
    field.placeholder = t.type === "review" ? "Твоё ревью кода…" : "Твой ответ";
    field.value = answer;
    field.oninput = () => set(field.value);
    b.append(field);
  }
  const out = el("div");
  const trialButton = btn("Запустить", async () => {
    if (isSQL) {
      await executeSQL();
      return;
    }
    out.replaceChildren(
      el("p", "Выполняется…"),
      btn("Остановить", () => api("cancel", {})),
    );
    try {
      const result = await api("code/" + t.id + "/trial", {
        answer,
        revision: t.revision,
        issue_id: t.issue_id,
      });
      out.replaceChildren(
        el("pre", result.log || "Выполнено без вывода"),
        el("small", result.seconds + " с"),
      );
      outputFiles(result, out);
    } catch (e) {
      out.replaceChildren(el("p", e.message, "warn"));
    }
  });
  async function executeSQL() {
    const sets = await sqlRun(files[t.project.entries[0]], t.project.sql);
    out.replaceChildren(
      ...sets.flatMap((data, i) => [
        el(
          "small",
          "Набор " +
            (i + 1) +
            " · строк " +
            data.rows.length +
            " · показаны первые 100",
        ),
        table(data.columns, data.rows.slice(0, 100)),
      ]),
    );
    return sets.map((x) => x.rows);
  }
  async function submit(check) {
    await flushNotes();
    const body = {
      answer,
      revision: t.revision,
      issue_id: t.issue_id,
      seconds: taskSeconds[t.issue_id] || 0,
    };
    if (check && isSQL) body.rows = await executeSQL();
    if (check && !isSQL)
      out.replaceChildren(
        el("p", "Проверяем…"),
        btn("Остановить", () => api("cancel", {})),
      );
    const dest = check ? "code/" + t.id + "/check" : "item/" + t.id;
    let result;
    try {
      result = await api(dest, body);
    } finally {
      if (!isSQL) out.replaceChildren();
    }
    taskSeconds[t.issue_id] = 0;
    course = check ? result.course : result;
    if (answer === body.answer) saveNote(k, { draft: null });
    await refresh();
    render();
    if(check) document.getElementById("task-"+t.id)?.querySelector(".result")?.replaceChildren(...caseOutput(result.verdict));
  }
  const actions = row();
  if (!coding)
    actions.append(
      btn(
        t.options || t.type === "predict" ? "Проверить" : "Сдать ответ",
        () => submit(false),
        "primary",
      ),
    );
  const checkButton=btn("Проверить код",()=>submit(true),"primary");
  if(coding)
    actions.append(
      trialButton,
      checkButton,
    );
  actions.append(
    btn(n.bookmark ? "★ В закладках" : "☆ В закладки", () => {
      saveNote(k, { bookmark: !n.bookmark });
      render();
    }),
  );
  out.className="result"; b.append(actions,out);
  const rowState = state.history.find((x) => x.item === k);
  if (t.mistake) {
    const m = t.mistake;
    const review = box(
      "Разбор ошибки",
      el("p", m.observed),
      el("p", m.reason),
      el("p", m.expected),
    );
    if (m.example) review.append(el("pre", m.example));
    async function advance(action) {
      await flushNotes();
      const result = await api(
        "variants/" + t.id + "/" + t.issue_id + "/" + action,
        {},
      );
      course = result.course;
      current = null;
      selection = "";
      await refresh();
      render();
      document
        .getElementById("task-" + result.variant)
        ?.scrollIntoView({ block: "start" });
    }
    if (t.variants_left)
      review.append(btn("Следующий вариант", () => advance("next"), "primary"));
    else
      review.append(
        el("p", "Новых вариантов в этом семействе нет.", "muted"),
        btn("Повторить этот вариант", () => advance("repeat")),
      );
    b.append(review);
  } else if (t.state.score != null)
    b.append(
      el(
        "p",
        Math.round(100 * t.state.score) + "% · " + (t.feedback || ""),
        t.state.score === 1 ? "good" : "warn",
      ),
    );
  else if (t.state.answer != null)
    b.append(
      el(
        "p",
        coding
          ? "Код сохранён · для оценки нажми «Проверить код»"
          : t.type === "oral"
            ? "Устный вопрос сохранён для разбора с помощником"
            : "Ответ сохранён на компьютере",
        "muted",
      ),
    );
  if (t.type === "predict") {
    const stateAns = (() => {
      if (t.state.answer == null) return null;
      try {
        return JSON.parse(t.state.answer);
      } catch {
        return t.state.answer;
      }
    })();
    const pr =
      n.predict_recheck &&
      stateAns != null &&
      String(n.predict_recheck.answer) === String(stateAns)
        ? n.predict_recheck
        : null;
    if (pr && pr.note) {
      const label =
        pr.llm_score === 1
          ? "Зачтено с оговоркой (исходный строгий балл: 0) · " + pr.note
          : pr.note;
      b.append(el("p", label, pr.llm_score === 1 ? "good" : "muted"));
    }
    if (t.state.score === 0 && aiReady && (!pr || pr.fallback)) {
      const recheckBtn = btn("Опечатка / формат? Проверить моделью", async (ev) => {
        const button = ev.currentTarget;
        button.disabled = true;
        button.textContent = "Проверяем…";
        try {
          const res = await api("item/" + t.id + "/recheck-predict", {});
          if (res.course) course = res.course;
          await refresh();
          render();
          if (res.fallback) toast(res.note || "Не удалось выполнить допроверку");
        } catch (err) {
          button.disabled = false;
          button.textContent = "Опечатка / формат? Проверить моделью";
          toast(err.message);
        }
      });
      b.append(recheckBtn);
    }
  }
  if (rowState?.pending && ["written", "review"].includes(t.type))
    b.append(
      btn("Проверить письменный ответ", () =>
        aiPreview({ kind: "grade", item: t.id, attempt: rowState.aid }),
      ),
    );
  if (t.reference) {
    b.append(
      details(
        "Эталон и критерии",
        el("p", t.reference),
        ...t.rubric.map((c) => el("p", c.points + " · " + c.full)),
      ),
    );
    if (rowState?.review)
      b.append(
        details(
          "Разбор помощника",
          el("p", rowState.review.feedback),
          ...rowState.review.items.map((c) =>
            el(
              "p",
              c.id +
                " · " +
                c.fraction +
                " · " +
                c.reason +
                " " +
                c.quotes.join(" "),
            ),
          ),
          btn("Оспорить", async () => {
            const reason=await askReason();
            if (reason) {
              await api("dispute/" + rowState.aid, { reason });
              await refresh();
              render();
            }
          }),
        ),
      );
  }
  const more = row(
    btn("Показать разбор", async () => {
      if (
        confirm(
          "Просмотр до сдачи обнулит самостоятельность этой попытки. Открыть?",
        )
      )
        popup(
          "Разбор",
          el("pre", (await api("reveal/" + t.id + "/0", {})).text),
        );
    }),
  );
  const unsure = select(
    [
      ["", "Уверенность"],
      ["sure", "Знаю"],
      ["unsure", "Сомневаюсь"],
      ["guess", "Угадываю"],
    ],
    n.confidence || (n.unsure ? "unsure" : ""),
  );
  unsure.onchange = () =>
    saveNote(k, {
      confidence: unsure.value,
      unsure: ["unsure", "guess"].includes(unsure.value),
    });
  const memo = el("textarea");
  memo.placeholder = "Моя заметка";
  memo.value = n.memo || "";
  memo.oninput = () => saveNote(k, { memo: memo.value });
  const reason = select(
    [
      "",
      "Не знал",
      "Забыл",
      "Не понял условие",
      "Синтаксис",
      "Граничный случай",
      "Неполный ответ",
      "Не хватило времени",
    ].map((v) => [v, v || "Причина затруднения"]),
    n.reason,
  );
  reason.onchange = () => saveNote(k, { reason: reason.value });
  actions.append(btn("📝 Заметка",()=>popup("Заметка",unsure,reason,memo)));
  b.append(more);
  if(coding){
    const grid=el("div",null,"workSplit"),right=el("div");
    const prompt=b.querySelector(".prompt");
    while(prompt.nextSibling)right.append(prompt.nextSibling);
    grid.append(prompt,right); b.append(grid);
  }
  return b;
}

async function controlView(info){
  liveCleanup();
  examCleanup();
  controlNow = !!info.session;
  $("#timer").hidden = controlNow;
  menu();
  if (controlNow) {
    shownObserver.disconnect();
    current = null;
    selection = "";
    if (modal.open) modal.close();
    layout.classList.add("no-left", "no-right");
    $("#side").replaceChildren();
    $("#toc").replaceChildren();
  } else {
    active="lesson";
    layout.classList.remove("no-left","no-right");
    course=await api("course");
    sectionId=getSection()?.id ?? course.days[0].sections[0].id;
    await refresh();render();return;
  }
  page.replaceChildren(el("h1","Отложенный контроль"));
  return takeExam(info.session);
}
function files() {
  page.append(
    row(btn("CSV попыток",async()=>
        download("attempts.csv", await (await fetch("/api/export/csv")).blob()),
      ),
      btn("Журнал JSON", async () =>
        download("study.json", JSON.stringify(state, null, 2)),
      ),
    ),
    box(
      "Резервная копия",
      el(
        "p",
        "Содержит весь курс, базу с черновиками, историей и диалогами. Для переноса закрой сервер и распакуй в папку новой установки. Для восстановления используй restore.py.",
      ),
      btn("Скачать ZIP", async () => {
        await flushNotes();
        location.href = "/api/export/backup";
      }),
    ),
  );
}
let selection = "";
document.addEventListener("selectionchange", () => {
  if (
    window.getSelection().toString().trim() &&
    main.contains(window.getSelection().anchorNode)
  )
    selection = controlNow ? "" : window.getSelection().toString();
});
async function bootApp() {
  await initClock();
  const info = await api("control");
  if (info.session) {
    active = "control";
    return controlView(info);
  }
  course = await api("course");
  sectionId = getSection()?.id ?? course.days[0].sections[0].id;
  await ensureDay(sectionId);
  await refresh();
  paintClock();
  const restored = JSON.parse(sessionStorage[readerKey("trail")] || "null");
  if (restored?.sectionId === sectionId) {
    trail = restored.trail;
    nodeId = restored.nodeId;
  }
  render();
  main.scrollTop = rememberedScroll;
}
bootApp().catch((e) => page.replaceChildren(el("pre", e.message)));

function readScale() {
  root.style.setProperty(
    "--size",
    (18 * (+localStorage.readScale || 100)) / 100 + "px",
  );
  root.style.setProperty(
    "--code-size",
    (16 * (+localStorage.codeScale || 100)) / 100 + "px",
  );
  document.body.classList.toggle("noWrap", localStorage.nowrap === "1");
}
readScale();
function readingSettings(){
  const selectors = [
    ["readScale", "Текст"],
    ["codeScale", "Код"],
  ].map(([key, title]) => {
    const s = select(
      [80, 90, 100, 110, 120, 130, 140, 150, 160].map((x) => [x, x + "%"]),
      localStorage[key] || 100,
    );
    s.onchange = () => {
      localStorage[key] = s.value;
      readScale();
    };
    return field(title, s);
  });
  const no = input("", "checkbox");
  no.checked = localStorage.nowrap === "1";
  no.onchange = () => {
    localStorage.nowrap = no.checked ? "1" : "0";
    readScale();
  };
  popup(
    "Чтение",
    ...selectors,
    row(no, "Не переносить строки примеров"),
    el("small", "Нажми на формулу, чтобы скопировать LaTeX."),
  );
};
page.addEventListener("click", async (e) => {
  const source = e.target.closest(".katex")?.querySelector("annotation");
  if (source) {
    await navigator.clipboard.writeText(source.textContent);
    toast("LaTeX скопирован");
  }
});
