"use strict";
let trail = [],
  nodeId = null,
  readingSelection = null;
const readerKey = (key) => "read:" + (state?.profile_id || "") + ":" + key;
const readState = (key, defaultValue = null) => {
  try {
    return JSON.parse(localStorage[readerKey(key)] ?? "null") ?? defaultValue;
  } catch {
    return defaultValue;
  }
};
const remember = (key, value) =>
  (localStorage[readerKey(key)] = JSON.stringify(value));
function elementById(id) {
  for (const day of course.days)
    for (const sec of day.sections) {
      const b = sec.blocks.find((x) => x.id === id);
      if (b) return { b, sec, day };
    }
}
function locationState() {
  const sec = getSection();
  const marks = editors
    .filter((e) => e.dom.isConnected)
    .map((e) => ({
      id: e.dom.closest("[data-variant]")?.dataset.variant,
      a: e.state.selection.main.anchor,
      h: e.state.selection.main.head,
      scroll: e.scrollDOM.scrollTop,
    }));
  const fields = Array.from(page.querySelectorAll("textarea")).map((e) => [
    e.selectionStart,
    e.selectionEnd,
    e.scrollTop,
  ]);
  const text = window.getSelection();
  if (text?.toString() && page.contains(text.anchorNode)) {
    const range = text.getRangeAt(0).cloneRange();
    const before = range.cloneRange();
    before.selectNodeContents(page);
    before.setEnd(range.startContainer, range.startOffset);
    readingSelection = {
      offset: before.toString().length,
      length: range.toString().length,
    };
  }
  const frames = {};
  for (const b of sec?.blocks || [])
    if (["sequence", "variants", "fold"].includes(b.kind))
      frames[b.id] = readState(b.kind + b.id);
  return {
    sectionId,
    revision: course.days.find((d) => d.sections.includes(sec))?.revision,
    nodeId,
    scroll: main.scrollTop,
    marks,
    fields,
    frames,
    selection: readingSelection,
    open: [...page.querySelectorAll("details")].map((e) => e.open),
  };
}
function restorePosition(s) {
  if (!s) return;
  main.scrollTop = s.scroll;
  for (const mark of s.marks || []) {
    const ed = editors.find(
      (e) => e.dom.closest("[data-variant]")?.dataset.variant === mark.id,
    );
    if (ed && ed.state.doc.length >= Math.max(mark.a, mark.h)) {
      ed.dispatch({ selection: { anchor: mark.a, head: mark.h } });
      ed.scrollDOM.scrollTop = mark.scroll;
    }
  }
  page.querySelectorAll("textarea").forEach((e, i) => {
    const a = s.fields?.[i];
    if (a) {
      e.setSelectionRange(a[0], a[1]);
      e.scrollTop = a[2];
    }
  });
  page.querySelectorAll("details").forEach((e, i) => {
    if (s.open?.[i] != null) e.open = s.open[i];
  });
  if (s.selection) {
    const walker = document.createTreeWalker(page, NodeFilter.SHOW_TEXT),
      r = document.createRange();
    let a = s.selection.offset,
      b = a + s.selection.length,
      n,
      started = false;
    while ((n = walker.nextNode())) {
      if (!started && a <= n.length) {
        r.setStart(n, Math.max(0, a));
        started = true;
      }
      if (started && b <= n.length) {
        r.setEnd(n, Math.max(0, b));
        const sel = getSelection();
        sel.removeAllRanges();
        sel.addRange(r);
        break;
      }
      a -= n.length;
      b -= n.length;
    }
  }
  main.scrollTop = s.scroll;
}
function persistTrail() {
  sessionStorage[readerKey("trail")] = JSON.stringify({
    trail,
    nodeId,
    sectionId,
  });
}
function resetTrail() {
  trail = [];
  nodeId = null;
  readingSelection = null;
  sessionStorage.removeItem(readerKey("trail"));
}
function renderPosition(s) {
  if (
    !s ||
    !course.days.some((d) => d.sections.some((sec) => sec.id === s.sectionId))
  )
    return;
  tickFlush();
  current = null;
  sectionId = s.sectionId;
  localStorage.section = sectionId;
  nodeId = s.nodeId;
  readingSelection = null;
  for (const [id, value] of Object.entries(s.frames || {})) {
    const dest = elementById(id);
    if (dest) remember(dest.b.kind + id, value);
  }
  render();
  restorePosition(s);
  persistTrail();
}
function backTo(level) {
  const s = trail[level];
  trail.length = level;
  renderPosition(s);
}
async function follow(id) {
  const dest = elementById(id);
  if (!dest) return toast("Ссылка больше не доступна");
  const i = trail.findIndex((s) => s.nodeId === id);
  if (i >= 0) {
    if (confirm("Это пояснение уже открыто. Вернуться к нему?")) backTo(i);
    return;
  }
  if (id === nodeId) return;
  const { sec, b } = dest;
  await ensureDay(sec.id);
  trail.push(locationState());
  renderPosition({ sectionId: sec.id, nodeId: id, scroll: 0 });
  const target = document.getElementById("b-" + id);
  if (target instanceof HTMLDetailsElement) target.open = true;
  target?.scrollIntoView({ block: "start" });
}
function media(node) {
  const area = el("div"),
    video = node.kind === "media",
    object = el(video ? "video" : "img");
  object.src = node.src;
  if (video) {
    object.controls = true;
    object.preload = "metadata";
    const pos = "video:" + node.id;
    object.onloadedmetadata = () => {
      object.currentTime = Math.min(
        readState(pos, node.timecode || 0),
        object.duration,
      );
    };
    object.ontimeupdate = () => remember(pos, object.currentTime);
    if (node.captions) {
      const track = el("track");
      track.kind = "captions";
      track.srclang = "ru";
      track.src = node.captions;
      track.default = true;
      object.append(track);
    }
    const speed = select(
      [0.5, 0.75, 1, 1.25, 1.5, 2].map((n) => [n, n + "×"]),
      1,
    );
    speed.onchange = () => (object.playbackRate = Number(speed.value));
    area.append(row("Скорость", speed));
  } else {
    object.alt = node.alt || "";
    object.tabIndex = 0;
    object.onclick = () => {
      const view = el("div", null, "imageView"),
        img = object.cloneNode();
      let zoom = 1;
      const scale = (x) => {
        zoom = Math.min(6, Math.max(0.5, x));
        img.style.width = zoom * 100 + "%";
      };
      scale(1);
      view.append(img);
      img.draggable = false;
      view.onpointerdown = (e) => {
        view.setPointerCapture(e.pointerId);
        let x = e.clientX,
          y = e.clientY;
        view.onpointermove = (v) => {
          view.scrollLeft += x - v.clientX;
          view.scrollTop += y - v.clientY;
          x = v.clientX;
          y = v.clientY;
        };
      };
      view.onlostpointercapture = () => (view.onpointermove = null);
      popup(
        node.caption || "Изображение",
        row(
          btn("−", () => scale(zoom / 1.3)),
          btn("100%", () => scale(1)),
          btn("+", () => scale(zoom * 1.3)),
          btn("Во весь экран", () => view.requestFullscreen()),
        ),
        view,
      );
    };
    object.onkeydown = (e) => {
      if (e.key === "Enter") object.click();
    };
  }
  area.append(object, el("small", node.caption || ""));
  if (video && node.transcript)
    area.append(details("Текстовая версия", el("p", node.transcript)));
  return area;
}
function example(b, lines = []) {
  const block = box(b.title || "");
  if (b.input) block.append(el("small", "Входные данные"), el("pre", b.input));
  const code = el("pre");
  b.body.split("\n").forEach((line, i) => {
    const text = el(
      "span",
      line + "\n",
      lines.includes(i + 1) ? "codeMark" : "",
    );
    code.append(text);
  });
  block.append(
    code,
    btn("Скопировать код", async () => {
      await navigator.clipboard.writeText(b.body);
      toast("Код скопирован");
    }),
  );
  if (b.output != null)
    block.append(el("small", "Ожидаемый вывод"), el("pre", b.output));
  if (b.comment) block.append(el("p", b.comment));
  return block;
}
function sequence(b) {
  const stage = el("div", null, "stage"),
    key = "sequence" + b.id;
  let index = readState(key, 0) % b.frames.length,
    timer;
  const play = btn("Проиграть", () => {
    if (timer) stop();
    else {
      if (index === b.frames.length - 1) move(0);
      play.textContent = "Пауза";
      timer = setInterval(() => {
        if (!stage.isConnected) return stop();
        move(index + 1);
      }, 1500);
    }
  });
  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Проиграть";
  }
  const move = (i) => {
    index = Math.max(0, Math.min(i, b.frames.length - 1));
    remember(key, index);
    const frame = b.frames[index];
    stage.replaceChildren(
      el("small", "Шаг " + (index + 1) + " из " + b.frames.length),
    );
    if (frame.src) stage.append(media(frame));
    if (frame.body) stage.append(el("p", frame.body));
    if (!frame.src && frame.caption) stage.append(el("small", frame.caption));
    if (frame.code_id)
      stage.append(example(elementById(frame.code_id).b, frame.lines || []));
    if (frame.question) {
      const input = el("textarea"),
        id = key + "/q" + index;
      input.value = readState(id, "");
      input.placeholder = "Твой прогноз";
      input.oninput = () => remember(id, input.value);
      stage.append(
        el("strong", frame.question),
        input,
        btn("Пропустить", () => move(index + 1)),
      );
    }
    if (frame.question || index === b.frames.length - 1) stop();
  };
  move(index);
  return box(
    b.title || "",
    stage,
    row(
      btn("Сначала", () => {
        stop();
        move(0);
      }),
      btn("Назад", () => {
        stop();
        move(index - 1);
      }),
      play,
      btn("Дальше", () => {
        stop();
        move(index + 1);
      }),
    ),
  );
}
function theory(b, section, embedded = false) {
  let area = el("article");
  const target = (id) => elementById(id)?.b;
  const embed = (id, lines) => {
    const item = target(id);
    return item?.kind === "code"
      ? example(item, lines)
      : item?.kind === "slot"
        ? btn("К заданию", () => follow(id))
        : theory(item, section, true);
  };
  if (b.kind === "fold") {
    area = details(b.title);
    if (b.html) {
      const body = el("div");
      body.innerHTML = b.html;
      area.append(body);
    }
    if (b.target)
      area.append(btn(b.label || "Открыть пояснение", () => follow(b.target)));
    area.open = readState("fold" + b.id, false);
    area.ontoggle = () => {
      if (area.isConnected) remember("fold" + b.id, area.open);
    };
  } else if (b.kind === "code") area = example(b, b.lines);
  else if (["image", "media"].includes(b.kind)) area = media(b);
  else if (b.kind === "sequence") area = sequence(b);
  else if (b.kind === "link")
    area.append(
      btn(b.label || target(b.target)?.title || b.target, () =>
        follow(b.target),
      ),
    );
  else if (b.kind === "compare") {
    area.className = "comparison";
    area.append(
      box(b.left_label || "До", embed(b.left, b.left_lines)),
      box(b.right_label || "После", embed(b.right, b.right_lines)),
    );
  } else if (b.kind === "variants") {
    const dest = el("div"),
      options = row(),
      key = "variants" + b.id;
    function choose(id) {
      remember(key, id);
      dest.replaceChildren(embed(id));
      [...options.children].forEach((c, i) =>
        c.classList.toggle("active", b.items[i] === id),
      );
    }
    b.items.forEach((id, i) =>
      options.append(
        btn(b.labels?.[i] || target(id)?.title || id, () => choose(id)),
      ),
    );
    const prev = readState(key);
    choose(b.items.includes(prev) ? prev : b.items[0]);
    area.append(options, dest);
  } else {
    area.innerHTML = b.html || "";
    area.querySelectorAll("a[href]").forEach((a) => {
      const url = a.getAttribute("href");
      if (url.startsWith("#"))
        a.onclick = (e) => {
          e.preventDefault();
          follow(url.slice(1));
        };
      else if (/^https?:/i.test(url)) {
        a.target = "_blank";
        a.rel = "noopener noreferrer";
      }
    });
  }
  if (!embedded && b.id) area.id = "b-" + b.id;
  return area;
}
