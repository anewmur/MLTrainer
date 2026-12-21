"""Author QA works from an independent read of candidate files. It never saves the course."""

import json, hashlib, time, sys, os, re
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter
import yaml
from fastapi import HTTPException
from . import variants, projects, images, docker_runtime

VERSION = "9.0"


def folders(course):
    return sorted(
        {
            p.name if p.parent == course else p.parent.name
            for pat in ("*/chapter.yaml", "*/index.md","day-*.md")
            for p in course.glob(pat)
        }
    )


def check_scope(course, scope):
    if scope and scope not in folders(course):
        raise HTTPException(422, "Папка дня не найдена.")


def stamp(course, scope):
    check_scope(course, scope)
    h = hashlib.sha256()
    env = dict(
        revision=VERSION,
        python=sys.version.split()[0],
        yaml=yaml.__version__,
        images={k: images.image_id(k) for k in images.PROFILES},
    )
    h.update(json.dumps(env, sort_keys=True).encode())

    def file(p):
        p = projects.local(course, p.relative_to(course).as_posix())
        h.update(p.relative_to(course).as_posix().encode())
        h.update(str(p.stat().st_size).encode())
        with p.open("rb") as f:
            while chunk := f.read(262144):
                h.update(chunk)

    file(course / "course.yaml")
    for folder in [scope] if scope else folders(course):
        total = 0
        base = projects.local(course, folder)
        if base.is_file():
            file(base)
            continue
        for root, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = sorted(
                d for d in dirs if not d.startswith(".") and d != "__pycache__"
            )
            for d in dirs:
                projects.local(course, (Path(root) / d).relative_to(course).as_posix())
            for name in sorted(files):
                if name.startswith("."):
                    continue
                p = Path(root) / name
                size = p.stat().st_size
                total += size
                if total > 1024**3 or (
                    p.suffix.lower() in (".yaml", ".md", ".py", ".txt", ".json")
                    and size > 5 * 1024**2
                ):
                    raise ValueError(f"{folder} · превышен лимит размера материала")
                file(p)
    return h.hexdigest(), env


def bank_counts(data):
    """Static bounds for separate practice and control banks. No student state."""
    tasks = list(data["tasks"].values())
    practice = [t for t in tasks if t["pool"] == "practice"]
    known = {t["family"] for t in practice}
    seen = {variants.fingerprint(t) for t in practice}

    def capacity(group):
        return min(
            len({t["family"] for t in group}),
            len({variants.fingerprint(t) for t in group}),
        )

    for sid, skill in data["skills"].items():
        ready = any(t["skill"] == sid for t in practice)
        for kind, rule in skill["profile"].items():
            group = [t for t in tasks if t["skill"] == sid and t["type"] == kind]
            available = [
                t
                for t in group
                if ready
                and t["pool"] == "control"
                and t["family"] not in known
                and variants.fingerprint(t) not in seen
                and not (
                    t.get("project") and t["project"]["checks"][0]["kind"] == "sql"
                )
            ]
            n = capacity(available) if kind != "oral" else 0
            total = capacity([t for t in group if t["pool"] == "practice"] + available)
            yield (
                sid,
                kind,
                capacity([t for t in group if t["pool"] == "practice"]),
                n,
                total,
            )


def bank_limits(data):
    counts = list(bank_counts(data))
    for sid, skill in data["skills"].items():
        possible = coverage = 0
        for key, kind, _, n, total in counts:
            if key != sid:
                continue
            rule = skill["profile"][kind]
            possible += rule["weight"] * min(1, n / rule["h"])
            coverage += rule["weight"] * min(1, total / rule["k"])
        yield sid, round(coverage, 1), round(possible, 1)


def inspect_content(course, scope, snapshot, execute, previous):
    trace = {"days": {}, "tasks": {}}
    data = snapshot(trace=trace, scope=scope)
    tasks = list(data["tasks"].values())
    lines = []

    def add(status, label, detail, location=""):
        lines.append(dict(status=status, label=label, detail=detail, location=location))

    add(
        "ok",
        "Импорт",
        "Кандидат прочитан отдельно. Активная версия и учебная история не менялись.",
    )
    if not scope:
        for sid, coverage, confirmation in bank_limits(data):
            add(
                "warn" if confirmation < 70 or coverage < 80 else "ok",
                "Возможности банка · " + data["skills"][sid]["title"],
                f"Верхняя оценка D — {coverage:g}%, C — {confirmation:g}%. "
                "Расчёт для нового профиля и раздельных банков с доступными проверками. "
                "Для уровня «Уверенный» нужны как минимум D 80% и C 70%.",
            )
    seen = set()
    practice = {t["family"] for t in tasks if t["pool"] == "practice"}
    fingerprints = {variants.fingerprint(t) for t in tasks if t["pool"] == "practice"}
    for day in data["days"]:
        folder = trace["days"][day["id"]]
        minutes = sum(s["minutes_total"] for s in day["sections"])
        add(
            "ok" if minutes <= 300 else "warn",
            day["title"],
            f"План {minutes} мин. Резерв до шести часов {max(360 - minutes, 0)} мин. Перерасход плана {max(minutes - 300, 0)} мин.",
            folder,
        )
    quotas = Counter()
    for spec in data["slots"].values():
        key = tuple(spec[k] for k in ("pool", "skill", "type", "difficulty"))
        quotas[key] += spec["quota"]
        group = [
            t
            for t in tasks
            if all(t[k] == spec[k] for k in ("pool", "skill", "type", "difficulty"))
        ]
        n = len({t["family"] for t in group})
        distinct = len({variants.fingerprint(t) for t in group})
        add(
            "error"
            if min(n, distinct) < quotas[key]
            else "warn"
            if min(n, distinct) <= quotas[key]
            else "ok",
            spec["id"],
            f"Норма {spec['quota']}, с предыдущими группами {quotas[key]}. Семейств {n}, различимых вариантов {distinct}. Резерв не более {max(min(n, distinct) - quotas[key], 0)}.",
        )
    for sid, kind, n, controls, total in bank_counts(data):
        if scope and not any(t["skill"] == sid for t in tasks):
            continue
        skill = data["skills"][sid]
        rule = skill["profile"][kind]
        add(
            "ok" if total >= rule["k"] and controls >= rule["h"] else "warn",
            skill["title"] + " · " + kind,
            f"В выбранном материале практика до {n}, независимый контроль до {controls}. Нужно {rule['k']}, включая {rule['h']} контрольных.",
        )
    hidden = Counter()
    for t in tasks:
        private = t["pool"] != "practice"

        def report(status, message):
            if private:
                hidden[status] += 1
            else:
                add(status, t["id"], message, trace["tasks"][t["id"]][1])

        old = previous.get("tasks", {}).get(t["id"])
        if (
            old
            and t["revision"] <= old["revision"]
            and {k: v for k, v in old.items() if k != "example_result"}
            != {k: v for k, v in t.items() if k != "example_result"}
        ):
            report("error", "Содержание изменилось без увеличения revision.")
        sig = variants.fingerprint(t)
        if sig in seen:
            report(
                "warn",
                "Повтор текста и вариантов. Перестановка ответов не даёт нового задания.",
            )
        seen.add(sig)
        if not private and not any(
            all(t[k] == spec[k] for k in ("pool", "skill", "type", "difficulty"))
            for spec in data["slots"].values()
        ):
            report("warn", "Нет соответствующего слота.")
        if t["pool"] == "control" and (
            t["family"] in practice
            or sig in fingerprints
            or t["type"] not in data["skills"][t["skill"]]["profile"]
        ):
            report("warn", "Конфликт с практикой или профилем навыка.")
        if "project" in t:
            p = t["project"]
            q = t.get("quality_variants")
            covered = {
                name for _, ids in (q or {}).get("negatives", []) for name in ids
            }
            uncovered = [
                c["id"]
                for c in p["checks"]
                if c.get("critical") and c["id"] not in covered
            ]
            if uncovered:
                report(
                    "error",
                    "Нет отрицательного примера для critical · " + ", ".join(uncovered),
                )
            if not q or p["checks"][0]["kind"] == "sql":
                report(
                    "skip",
                    "Нет эталона проекта или проверка требует браузерной SQLite.",
                )
                continue
            if not q["negatives"]:
                report("warn", "Нет примеров с известными ошибками.")
        elif t["type"] != "code":
            continue
        if not execute:
            report("skip", "Для проверки решений нужен отдельный запуск в Docker.")
            continue
        try:
            if "project" in t:
                reference = projects.run(p, q["reference"])
                report(
                    "ok" if reference["result"] == "passed" else "error",
                    "Эталон · " + reference["result"],
                )
                for i, (answer, required) in enumerate(q["negatives"], 1):
                    res = projects.run(p, answer)
                    failed = {
                        c["id"]
                        for c, test in zip(p["checks"], res["cases"])
                        if not test["passed"]
                    }
                    good = set(required) <= failed
                    report(
                        "ok" if good else "error",
                        f"Дефект {i} · ожидались отказы по {', '.join(required)}. Фактически {', '.join(sorted(failed)) or 'нет'}.",
                    )
            else:
                positive = docker_runtime.run_isolated(t["solution"], t["check"])
                report(
                    "ok" if positive["result"] == "passed" else "error",
                    "Эталон функции · " + positive["result"],
                )
                if t["starter"].strip() and t.get("subtype") != "blank":
                    negative = docker_runtime.run_isolated(t["starter"], t["check"])
                    report(
                        "ok" if negative["result"] == "failed" else "error",
                        "Проверка ошибочной заготовки · " + negative["result"],
                    )
                else:
                    report("skip", "Нет заполненного ошибочного варианта.")
        except HTTPException as e:
            report("skip", "Исполнение не подтверждено. " + str(e.detail)[:260])
    for status, count in hidden.items():
        add(
            status,
            "Закрытый банк",
            f"Проверок с этим статусом · {count}. Содержимое скрыто.",
        )
    add(
        "skip",
        "Редакционная проверка",
        "Смысл примеров, корректность формул и соответствие источнику проверяет рецензент. Автоматического подтверждения этих свойств нет.",
    )
    return lines


def install(app, database, snapshot, course, available):
    @app.get("/api/quality/plan")
    def plan(scope: str = ""):
        with database(write=False) as conn:
            available(conn)
            last = conn.execute(
                "SELECT digest,report FROM quality_reports WHERE scope=? ORDER BY id DESC LIMIT 1",
                (scope,),
            ).fetchone()
        result = dict(
            scopes=folders(course),
            last=json.loads(last[1]) if last else None,
            stale=False,
        )
        if last:
            try:
                result["stale"] = last[0] != stamp(course, scope)[0]
            except (OSError, ValueError, HTTPException):
                result["stale"] = True
        return result

    @app.post("/api/quality")
    def run(execute: bool = False, scope: str = ""):
        start = time.monotonic()
        with database() as conn:
            available(conn)
            row = conn.execute("SELECT payload FROM cache WHERE id=1").fetchone()
            previous = json.loads(row[0]) if row else {}
        check_scope(course, scope)
        digest, env = "", {}
        try:
            digest, env = stamp(course, scope)
            lines = inspect_content(course, scope, snapshot, execute, previous)
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            yaml.YAMLError,
            AttributeError,
            RecursionError,
            IndexError,
        ) as e:
            lines = [
                dict(
                    status="error",
                    label="Импорт",
                    detail=str(e).splitlines()[0][:230] if str(e) else type(e).__name__,
                )
            ]
        report = dict(
            scope=scope or "Весь курс",
            at=datetime.now(timezone.utc).isoformat(),
            duration=round(time.monotonic() - start, 2),
            environment=env,
            execute=execute,
            digest=digest,
            lines=lines,
            summary=dict(Counter(l["status"] for l in lines)),
        )
        with database() as conn:
            available(conn)
            conn.execute(
                "INSERT INTO quality_reports(scope,digest,report) VALUES(?,?,?)",
                (scope, digest, json.dumps(report, ensure_ascii=False)),
            )
        return report

    @app.post("/api/quality/reveal")
    def reveal(scope: str = "", confirm: bool = False):
        if not confirm:
            raise HTTPException(409, "Сначала подтвердите раскрытие семейств.")
        with database() as conn:
            available(conn)
        check_scope(course, scope)
        try:
            data = snapshot(scope=scope)
        except Exception as exc:
            raise HTTPException(422, "Сначала исправьте ошибки импорта.") from exc
        tasks = [t for t in data["tasks"].values() if t["pool"] == "control"]
        with database() as conn:
            available(conn)
            for t in tasks:
                conn.execute(
                    "INSERT OR IGNORE INTO author_seen(family,fingerprint) VALUES(?,?)",
                    (t["family"], variants.fingerprint(t)),
                )
        return [
            dict(
                id=t["id"],
                family=t["family"],
                prompt=t["prompt"],
                type=t["type"],
                explanation=t["explanation"],
            )
            for t in tasks
        ]
