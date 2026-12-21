"use strict";
function outputFiles(result, out) {
  for (const file of (result.previews || []).slice(0, 10)) {
    if (
      typeof file?.png === "string" &&
      file.png.startsWith("iVBOR") &&
      file.png.length < 5600000
    ) {
      const img = el("img");
      img.src = "data:image/png;base64," + file.png;
      img.alt = file.name;
      img.style.maxWidth = "100%";
      out.append(el("small", file.name), img);
    } else if (typeof file?.text === "string") {
      out.append(el("small", file.name), el("pre", file.text.slice(0, 16000)));
    }
  }
}
function outcomePanel(result) {
  const pane = box(
    result.mode === "static"
      ? "Проверка YAML · без запуска"
      : result.mode === "trial"
        ? "Пробный запуск"
        : result.mode === "live"
          ? "Запуск Compose"
          : "Проверка в Docker",
  );
  if (result.mode !== "trial") {
    const good = result.result === "passed";
    pane.append(
      el(
        "strong",
        good
          ? result.mode === "static"
            ? "Контракт выполнен. Сервисы не запускались."
            : "Проверки пройдены"
          : "Есть ошибки",
        good ? "good" : "warn",
      ),
    );
    const passed = result.cases.filter((c) => c.passed);
    for (const c of result.cases.filter((c) => !c.passed))
      pane.append(el("p", c.case + " — " + c.error, "warn"));
    if (passed.length)
      pane.append(
        details(
          "Пройдено " + passed.length + " из " + result.cases.length,
          ...passed.map((c) => el("p", "✓ " + c.case)),
        ),
      );
  }
  if (result.points?.length)
    pane.append(table(["Глубина", "ROC-AUC"], result.points));
  if (result.log) pane.append(el("pre", result.log));
  else if (result.mode === "trial")
    pane.append(el("small", "Выполнено без вывода"));
  outputFiles(result, pane);
  return pane;
}
async function probeEnvironment() {
  popup(
    "Среда исполнения",
    el("p", "Проверяю движок, Compose и локальные образы…"),
  );
  const info = await api("environment", {});
  if (!modal.open) return;
  popup(
    "Среда исполнения",
    el(
      "p",
      !info.cli
        ? "Команда docker не найдена."
        : !info.engine
          ? "Движок не отвечает. Запустите Docker Desktop."
          : "Движок · " +
            info.engine +
            " / Compose · " +
            (info.compose || "нет"),
    ),
    table(
      ["Профиль", "Образ"],
      Object.entries(info.profiles).map(([p, v]) => [
        p,
        { ready: "Есть локально", unset: "Не настроен", missing: "Недоступен" }[
          v
        ],
      ]),
    ),
    el(
      "p",
      "На диске приложения свободно " +
        info.disk +
        " ГБ. Образы хранятся на диске Docker.",
    ),
    el(
      "p",
      "Запустите prepare.cmd рядом со start.cmd и выберите нужные профили. Для Compose и HTTP нужен core. Установленные образы можно использовать без интернета.",
    ),
  );
}
function labIframe(kind, stand, panel, close) {
  const port = kind === "airflow" ? 18765 : 18766;
  if (stand.url !== "http://127.0.0.1:" + port)
    throw Error("Неизвестный адрес стенда");
  const frame = el("iframe");
  frame.title = "Стенд " + kind;
  frame.setAttribute(
    "sandbox",
    "allow-scripts allow-same-origin allow-forms allow-downloads",
  );
  frame.referrerPolicy = "no-referrer";
  frame.src = stand.url;
  const link = el("a", "В новой вкладке ↗");
  link.href = stand.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  const slider = input(localStorage.labWidth || "52", "range");
  slider.min = 32;
  slider.max = 69;
  slider.setAttribute("aria-label", "Ширина стенда");
  slider.oninput = () => {
    localStorage.labWidth = slider.value;
    layout.style.setProperty("--frame-width", slider.value + "%");
  };
  slider.oninput();
  const end = new Date(stand.expires * 1000).toLocaleTimeString();
  panel.replaceChildren(
    row(
      el("strong", kind === "airflow" ? "Airflow" : "MLflow"),
      link,
      btn("Обновить", () => (frame.src = stand.url)),
      btn("Остановить стенд", close),
    ),
    row(el("small", stand.source + " · до " + end), slider),
    ...(stand.password
      ? [
          el(
            "small",
            "Вход · student / " +
              stand.password +
              " · откройте equipment и запустите DAG",
          ),
        ]
      : []),
    frame,
  );
  panel.classList.add("running");
}
async function workshopPage(kind) {
  const area = el("section", null, "lab-work"),
    side = el("section", null, "lab-preview");
  const wrap = el("div", null, "lab-grid");
  wrap.append(area, side);
  page.append(wrap);
  const data = await api("workshops");
  if (!wrap.isConnected) return;
  const item = data.items[kind],
    key = "lab:" + kind + "@1",
    isYaml = item.editor.endsWith(".yaml");
  const doc = el("a", "Документация ↗");
  doc.href = item.docs;
  doc.target = "_blank";
  doc.rel = "noopener noreferrer";
  const editor = el("div"),
    out = el("div"),
    history = el("div");
  let answer = listKey(key).draft ?? item.initial;
  const changed = (v) => {
    answer = v;
    saveNote(key, { draft: v });
  };
  practiceContext={id:"lab:"+kind,prompt:item.prompt,text:()=>answer+"\n"+out.innerText};drawAssistant();
  area.append(
    el("p", item.prompt, "prompt"),
    row(el("small", item.editor + " · " + item.runtime), doc),
    editor,
  );
  if (isYaml) {
    const text = el("textarea", null, "yaml-input");
    text.value = answer;
    text.wrap = "off";
    text.spellcheck = false;
    text.setAttribute("aria-label", "compose.yaml");
    text.oninput = () => changed(text.value);
    text.onkeydown = (e) => {
      if (e.key === "Tab") {
        e.preventDefault();
        text.setRangeText("  ", text.selectionStart, text.selectionEnd, "end");
        changed(text.value);
      }
    };
    editor.append(text);
  } else
    editors.push(
      codeEditor(editor, answer, changed, root.classList.contains("dark")),
    );
  const entries = data.history.filter((h) => h.kind === kind);
  function timeline() {
    history.replaceChildren(
      el(
        "small",
        "Практикум ведёт отдельный журнал. Оценки курса не меняются.",
      ),
    );
    if (entries.length)
      history.append(
        details(
          "Последние проверки · " + entries.length,
          ...entries
            .slice(0, 10)
            .map((h) =>
              details(
                (h.time
                  ? new Date(h.time.replace(" ", "T") + "Z")
                  : new Date()
                ).toLocaleString() +
                  " · " +
                  (h.mode === "static" ? "YAML" : "Docker") +
                  " · " +
                  (h.result === "passed" ? "верно" : "есть ошибки"),
                outcomePanel(h),
              ),
            ),
        ),
      );
  }
  let busy = false;
  async function run(action) {
    if (busy) return;
    busy = true;
    const sent = answer;
    out.replaceChildren(
      row(
        el("p", "Проверяю…"),
        ...(isYaml && action === "check"
          ? []
          : [btn("Остановить", () => api("cancel", {}))]),
      ),
    );
    try {
      await flushNotes();
      const result = await api("workshops/" + kind + "/" + action, {
        answer: sent,
      });
      out.replaceChildren(outcomePanel(result));
      if (sent !== answer)
        out.prepend(
          el(
            "small",
            "Редактор изменился после запуска. Результат относится к предыдущему тексту.",
          ),
        );
      if (action !== "trial") {
        entries.unshift(result);
        timeline();
      }
    } catch (e) {
      out.replaceChildren(el("p", e.message, "warn"));
    } finally {
      busy = false;
      out.scrollIntoView({ block: "nearest" });
    }
  }
  editor.onkeydown = (e) => {
    if (e.ctrlKey && e.key === "Enter") {
      e.preventDefault();
      run(isYaml ? "check" : "trial");
    }
  };
  const actions = isYaml
    ? [
        btn("Проверить YAML", () => run("check"), "primary"),
        btn("Запустить Compose", () => run("live")),
      ]
    : [
        btn("Запустить", () => run("trial")),
        btn("Проверить код", () => run("check"), "primary"),
      ];
  area.append(
    row(
      ...actions,
      btn("Исходный код", async () => {
        if (!confirm("Сохранить текущий текст в резерв и вернуть заготовку?"))
          return;
        saveNote(key, { memo: answer, draft: item.initial });
        render();
      }),
    ),
    out,
    history,
  );
  timeline();
  if (listKey(key).memo)
    history.append(
      btn("Вернуть текст до сброса", async () => {
        saveNote(key, { draft: listKey(key).memo, memo: answer });
        render();
      }),
    );
  function info() {
    side.classList.remove("running");
    const hint = details("Подсказка", el("p", item.tip));
    if (isYaml) {
      side.replaceChildren(
        box(
          "Как идут данные",
          el(
            "pre",
            kind === "compose"
              ? "data:8000   →   trainer\n[2, 4, 9]       mean = 5"
              : "trainer   →   metrics   →   report\nзапись         том          чтение",
          ),
          el(
            "p",
            "Редактируй значения в заготовке. Образы и команды сервисов фиксированы. Другие директивы здесь недоступны.",
          ),
          hint,
          details(
            "Разобранный пример на другом сервисе",
            el(
              "p",
              kind === "compose"
                ? "Сервис api уже стартовал, но ещё загружает модель. Без проверки готовности клиент может прийти раньше, чем откроется порт. Сначала api подтверждает готовность, затем Compose запускает client."
                : "Контейнер fit завершился. Чтобы predict увидел модель после этого, оба контейнера подключают один том, а predict ждёт успешного завершения fit.",
            ),
            el("pre", item.example),
            el(
              "small",
              "Фрагмент для чтения. В упражнении используются другие имена сервисов и команды.",
            ),
          ),
        ),
        box(
          "Порядок запуска",
          el(
            "p",
            "1. config проверяет собранный план.\n2. up создаёт сервисы.\n3. ps и logs показывают результат.\n4. down -v удаляет стенд и его том.",
          ),
          el(
            "small",
            "Для реального запуска нужен Docker Compose и профиль core.",
          ),
        ),
      );
    } else if (kind === "http") {
      side.replaceChildren(
        box(
          "Ответы сервиса",
          table(
            ["GET /values", "Статус"],
            [
              ["Первый запрос", "503"],
              ["Второй запрос", "200 · [2, 4, 9]"],
            ],
          ),
          hint,
        ),
      );
    } else {
      const status = el("p");
      const open = async () => {
        status.textContent = "Запуск веб-интерфейса может занять до 2,5 минут…";
        try {
          const stand = await api("stand/" + kind + "/open", {});
          if (side.isConnected) display(stand);
        } catch (e) {
          status.textContent = e.message;
        }
      };
      const message =
        kind === "airflow"
          ? "В интерфейсе открыт эталонный DAG equipment. Твой DAG проверяется отдельно в одноразовом контейнере."
          : "Стенд показывает глубины и ROC-AUC последней проверки. Если метрик ещё нет, откроется учебный пример. Для нового снимка останови и снова открой стенд.";
      side.replaceChildren(
        box(
          "Встроенный браузер",
          el("p", message),
          btn("Открыть стенд", open, "primary"),
          status,
          el(
            "small",
            "Локальный интерфейс доступен 30 минут. Закрытие страницы не останавливает сервис.",
          ),
          hint,
        ),
      );
    }
  }
  function display(stand) {
    labIframe(kind, stand, side, async () => {
      await api("stand/" + kind + "/close", {});
      info();
    });
  }
  if (data.stands[kind]) display(data.stands[kind]);
  else info();
  for (const k of Object.keys(data.stands).filter((k) => k !== kind))
    area.append(
      btn("Остановить " + k, async () => {
        await api("stand/" + k + "/close", {});
        render();
      }),
    );
}
async function previewAsset(name, data) {
  const raw = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
  if (/\.(sqlite|db)$/i.test(name)) {
    const [{ rows }] = await sqlRun(
      "SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name",
      [{ format: "db", data }],
    );
    return popup(
      name,
      ...rows.slice(0, 40).map(([n, ddl]) =>
        details(
          n,
          el("pre", ddl),
          btn("Первые 100 строк", async (e) => {
            const [set] = await sqlRun(
              'SELECT * FROM "' + n.replaceAll('"', '""') + '" LIMIT 100',
              [{ format: "db", data }],
            );
            e.target.replaceWith(table(set.columns, set.rows));
          }),
        ),
      ),
    );
  }
  if (/\.(png|jpe?g)$/i.test(name)) {
    const im = el("img");
    im.src =
      "data:image/" +
      (name.toLowerCase().endsWith("png") ? "png" : "jpeg") +
      ";base64," +
      data;
    im.style.maxWidth = "100%";
    return popup(name, im);
  }
  if (/\.(csv|txt|json|ya?ml|sql|md)$/i.test(name))
    return popup(
      name,
      el("pre", new TextDecoder().decode(raw.slice(0, 64000))),
    );
  const preview = await api("preview", { name, data });
  popup(name, el("pre", preview.text));
}
