"use strict";
async function quality(scope = "") {
  const host = el("div");
  page.replaceChildren(
    el("h1", "Качество материала"),
    el(
      "p",
      "Импорт и проверка до активации курса. Рабочие главы и учебные попытки сохраняются.",
    ),
    host,
  );
  try {
    const plan = await api("quality/plan?scope=" + encodeURIComponent(scope));
    if (!host.isConnected) return;
    const picker = select(
      [["", "Весь курс"], ...plan.scopes.map((f) => [f, f])],
      scope,
    );
    picker.onchange = () => quality(picker.value);
    const out = el("div", null, "quality-report");
    const report = (r) => {
      const status = {
        ok: "Пройдено",
        error: "Ошибка",
        warn: "Внимание",
        skip: "Не проверено",
      };
      const results = el("div");
      const filter = select(
        [
          ["", "Все результаты"],
          ...Object.entries(status).map(([v, n]) => [
            v,
            n + " · " + (r.summary[v] || 0),
          ]),
        ],
        "",
      );
      const show = () =>
        results.replaceChildren(
          ...r.lines
            .filter((l) => !filter.value || l.status === filter.value)
            .map((l) =>
              box(
                l.label,
                el(
                  "small",
                  status[l.status] + (l.location ? " · " + l.location : ""),
                  l.status === "ok" ? "good" : "warn",
                ),
                el("p", l.detail),
              ),
            ),
        );
      filter.onchange = show;
      show();
      out.replaceChildren(
        el("h2", "Отчёт · " + r.scope),
        el(
          "small",
          new Date(r.at).toLocaleString() +
            " · " +
            r.duration +
            " с · " +
            (r.execute ? "Запрошено исполнение" : "Статическая проверка"),
        ),
        row(
          filter,
          btn("Скачать JSON", () =>
            download("quality.json", JSON.stringify(r, null, 2)),
          ),
        ),
        details(
          "Версии и отпечаток",
          el(
            "pre",
            JSON.stringify({ sha256: r.digest, ...r.environment }, null, 2),
          ),
        ),
        results,
      );
    };
    let busy = false;
    const run = async (execute) => {
      if (busy) return;
      if (
        execute &&
        !confirm(
          "Запустить эталоны и заведомо ошибочные варианты только в Docker? Используй доверенные материалы.",
        )
      )
        return;
      busy = true;
      picker.disabled = true;
      out.textContent = "Проверяю…";
      try {
        report(
          await api(
            "quality?scope=" +
              encodeURIComponent(scope) +
              "&execute=" +
              execute,
            {},
          ),
        );
      } catch (e) {
        out.textContent = e.message;
      } finally {
        busy = false;
        picker.disabled = false;
      }
    };
    host.append(
      field("Область проверки", picker),
      box(
        "План проверки",
        el(
          "p",
          "Формат, версии, ссылки, время, семейства, пустые места в банке. Расширенная проверка запускает ещё и эталоны с примерами ошибок.",
        ),
        el(
          "small",
          "Без платных вызовов. При выборе занятия покрытие оценивается только внутри него.",
        ),
      ),
      row(
        btn("Проверить материал", () => run(false), "primary"),
        btn("Проверить с Docker", () => run(true)),
      ),
      out,
    );
    if (plan.last) {
      report(plan.last);
      if (plan.stale)
        out.prepend(
          el(
            "strong",
            "Отчёт устарел. Изменились файлы или среда проверки.",
            "warn",
          ),
        );
    }
  } catch (e) {
    host.textContent = e.message;
  }
}
