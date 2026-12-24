"""Read project manifests as data. Execution is delegated to a disposable environment."""

from base64 import b64encode, b64decode
from collections import Counter
import json
from pathlib import PurePosixPath
import re
import time
import yaml
from fastapi import HTTPException


def relative(value):
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[\w./ -]+", value)
        or any(x in (".", "..", "") or x.endswith((".", " ")) for x in value.split("/"))
        or PurePosixPath(value).is_absolute()
    ):
        raise ValueError(f"Недопустимый относительный путь {value!r}")
    return value


def local(folder, name):
    current = folder.resolve()
    for part in relative(name).split("/"):
        current = current / part
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            raise ValueError(f"Ссылка запрещена — {name}")
    if not current.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Путь вне проекта")
    return current


def load_task(node, folder):
    manifest = local(folder, node["project_path"])
    folder = manifest.parent
    project = yaml.safe_load(manifest.read_text("utf-8-sig"))
    if project["schema"] != 1:
        raise ValueError("Нужна schema 1 проекта")
    starter = local(folder, project["starter"])
    if not starter.is_dir():
        raise ValueError("starter должен быть каталогом")
    total = 0

    def read(path):
        nonlocal total
        total += path.stat().st_size
        if total > 8 * 1024 * 1024:
            raise ValueError("Проект превышает 8 МБ")
        return path.read_bytes()

    def asset(name):
        p = local(folder, name)
        if p.is_relative_to(starter):
            raise ValueError("Ресурс или проверка внутри starter")
        return p

    def encoded(p):
        return b64encode(read(p)).decode()

    def files(path):
        for p in path.rglob("*"):
            rel = p.relative_to(path).as_posix()
            p = local(path, rel)
            if p.is_file():
                yield rel, p

    initial = {name: read(p).decode("utf-8-sig") for name, p in files(starter)}
    if not initial or len(initial) > 32 or sum(map(len, initial.values())) > 200000:
        raise ValueError("Нужны 1–32 текстовых файла до 200 тыс. символов")
    assets = {}
    if "stages" in project:
        if "entry" in project or "resources" in project:
            raise ValueError("Нельзя смешивать stages и entry/resources")
        assets = {
            name: encoded(asset(path)) for name, path in project["assets"].items()
        }
        stages = project["stages"]
    else:
        inputs = {}
        for name in project.get("resources", []):
            path = asset(name)
            if path in starter.parents:
                raise ValueError("Ресурсы пересекаются со starter")
            pairs = files(path) if path.is_dir() else [("", path)]
            for suffix, p in pairs:
                dest = name + "/" + suffix if suffix else name
                assets[str(len(inputs))] = encoded(p)
                inputs[dest] = "asset." + str(len(inputs))
        stages = [dict(id="main", entry=project["entry"], inputs=inputs, outputs={})]
    known = {}
    for s in stages:
        sid = s["id"]
        if (
            not re.fullmatch(r"[a-z0-9_-]+", sid)
            or sid in known
            or relative(s["entry"]) not in initial
        ):
            raise ValueError("Некорректный id или entry стадии")
        deps = s.get("depends_on", [])
        if not set(deps) <= known.keys():
            raise ValueError("Стадии следует перечислять после зависимостей")
        names = set(initial)
        for dest, ref in s["inputs"].items():
            parts = ref.split(".")
            if not (
                (len(parts) == 2 and parts[0] == "asset" and parts[1] in assets)
                or (
                    len(parts) == 3
                    and parts[0] == "stage"
                    and parts[1] in deps
                    and parts[2] in known[parts[1]]
                )
            ):
                raise ValueError("Неизвестный вход или не указана зависимость")
            names.add(relative(dest))
        for dest in s["outputs"].values():
            if not relative(dest).startswith("out/"):
                raise ValueError("Выход должен быть в out/")
            names.add(dest)
        if len(names) != len(initial) + len(s["inputs"]) + len(s["outputs"]) or any(
            any(parent.as_posix() in names for parent in PurePosixPath(p).parents)
            for p in names
        ):
            raise ValueError("Пересечение путей проекта")
        known[sid] = s["outputs"]
    checks = []
    for rule in project["checks"]:
        kind = rule["kind"]
        sid = rule.get("stage", "main")
        if (
            sid not in known
            or kind not in {"sql", "io", "pytest"}
            or type(rule["points"]) != int
            or rule["points"] < 1
            or rule["id"] in [c["id"] for c in checks]
            or not set(rule.get("depends_on", [])) <= {c["id"] for c in checks}
        ):
            raise ValueError("Проверьте тип, баллы, зависимости и стадию проверки")
        raw = read(asset(rule["file"])).decode("utf-8-sig")
        test = raw if kind == "pytest" else yaml.safe_load(raw)
        if kind == "sql":
            if (
                len(stages) != 1
                or not isinstance(test["expected_rows"], list)
                or type(test["ordered"]) != bool
            ):
                raise ValueError("SQL требует одну стадию, expected_rows и ordered")
            db = test["database"]
            test["fixture"] = dict(
                format="sql" if db.endswith(".sql") else "db", data=encoded(asset(db))
            )
            if test.get("allow_dml"):
                if not isinstance(test.get("inspect"), str) or not re.match(
                    r"(?is)^\s*select\s+", test["inspect"]
                ):
                    raise ValueError("Для allow_dml нужен проверочный SELECT в inspect")
                test["fixture"].update(allow_dml=True, inspect=test["inspect"])
        if kind == "io" and (not test["cases"] or not test["function"].isidentifier()):
            raise ValueError("Нужны function и cases")
        checks.append(dict(rule, stage=sid, test=test))
    if sum(c["points"] for c in checks) != 100 or (
        any(c["kind"] == "sql" for c in checks)
        and any(c["kind"] != "sql" or not c.get("public") for c in checks)
    ):
        raise ValueError(
            "Сумма должна быть 100. В SQL-режиме разрешены только открытые наборы данных."
        )
    limits = project.get("limits", {})
    node["project"] = dict(
        initial=initial,
        assets=assets,
        stages=stages,
        checks=checks,
        runtime=project["runtime"],
        seed=int(project.get("seed", 0)),
        timeout=min(180, max(1, int(limits.get("seconds", 180)))),
    )
    if not isinstance(project["runtime"], str) or not re.fullmatch(
        r"[a-z0-9_-]{1,32}", project["runtime"]
    ):
        raise ValueError("Недопустимый профиль исполнения")
    if "preview" in project:
        keys = project["preview"]
        if (
            not isinstance(keys, list)
            or len(keys) > 20
            or not all(isinstance(k, str) and k in assets for k in keys)
        ):
            raise ValueError("preview должен перечислять открытые ключи assets")
        node["project"]["preview"] = keys
    if "http" in project:
        routes = project["http"]
        if not isinstance(routes, list) or len(routes) > 30:
            raise ValueError("Ожидается список маршрутов http")
        for r in routes:
            if (
                r.get("method") not in ("GET", "POST", "PUT", "DELETE", "PATCH")
                or not r["path"].startswith("/")
                or not isinstance(r["responses"], list)
                or not r["responses"]
            ):
                raise ValueError("Проверьте method, path, responses")
            for reply in r["responses"]:
                if (
                    not 200 <= int(reply["status"]) <= 599
                    or not 0 <= int(reply.get("delay_ms", 0)) <= 5000
                ):
                    raise ValueError("Недопустимый ответ http")
        node["project"]["http"] = routes
    quality = project.get("quality")
    if quality:

        def variant(name):
            path = asset(name)
            content = {n: read(p).decode("utf-8-sig") for n, p in files(path)}
            if content.keys() != initial.keys():
                raise ValueError(f"{name} — состав файлов отличается от starter")
            return json.dumps(content, ensure_ascii=False)

        negatives = []
        for bad in quality.get("negative_cases", []):
            if not bad.get("must_fail") or not set(bad["must_fail"]) <= {
                c["id"] for c in checks
            }:
                raise ValueError("must_fail требует ID проверок")
            negatives.append([variant(bad["starter"]), bad["must_fail"]])
        node["quality_variants"] = dict(
            reference=variant(quality["reference"]), negatives=negatives
        )
    node["starter"] = json.dumps(initial, ensure_ascii=False)


def public(project):
    sql = project["checks"][0]["kind"] == "sql"
    return dict(
        entries=[s["entry"] for s in project["stages"]],
        inputs={s["id"]: list(s["inputs"]) for s in project["stages"]},
        sql=[c["test"]["fixture"] for c in project["checks"]] if sql else [],
        runtime=project["runtime"],
        preview={
            next(
                (
                    dest
                    for stage in project["stages"]
                    for dest, ref in stage["inputs"].items()
                    if ref == "asset." + k
                ),
                k,
            ): project["assets"][k]
            for k in project.get("preview", [])
        },
    )


def compare_rows(rows, check):
    if not isinstance(rows, list) or not all(isinstance(row, list) for row in rows):
        return False
    expected = check["expected_rows"]
    if check["ordered"]:
        return rows == expected
    return Counter(map(tuple, rows)) == Counter(map(tuple, expected))


def verdict(checks, results):
    cases = []
    score = 0
    failed = set()
    critical = False
    for check in checks:
        cid = check["id"]
        points = results.get(cid, 0)
        if failed.intersection(check.get("depends_on", [])):
            points = 0
        if points != 1:
            failed.add(cid)
            critical |= bool(check.get("critical"))
        score += points * check["points"]
        cases.append(
            dict(
                case=cid if check.get("public") else len(cases) + 1,
                passed=points == 1,
                error=f"{points * check['points']:g} из {check['points']}",
            )
        )
    return dict(
        result="passed" if not failed else "failed",
        cases=cases,
        critical=critical,
        score=min(49 if critical else 100, score) / 100,
    )


def run(project, answer, rows=None, trial=False, local=False):
    from .docker_runtime import execute_json, execute_local

    try:
        sources = json.loads(answer)
        if set(sources) != set(project["initial"]) or not all(
            isinstance(v, str) for v in sources.values()
        ):
            raise ValueError
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(422, "Состав файлов решения изменился") from exc
    checks = project["checks"]
    if checks[0]["kind"] == "sql":
        if not isinstance(rows, list) or len(rows) != len(checks):
            raise HTTPException(
                422, "Запрос должен вернуть результат по каждому набору"
            )
        result = verdict(
            checks,
            {
                c["id"]: int(compare_rows(res, c["test"]))
                for c, res in zip(checks, rows)
            },
        )
        for case, c, res in zip(result["cases"], checks, rows):
            if not case["passed"]:
                expected = c["test"]["expected_rows"]
                missing = Counter(map(tuple, expected)) - Counter(map(tuple, res))
                extra = Counter(map(tuple, res)) - Counter(map(tuple, expected))
                hint = "Нарушен порядок строк."
                if missing or extra:
                    hint = " ".join(
                        f"{msg} {row!r} × {count}."
                        for msg, items in [
                            ("Не хватает", missing),
                            ("Лишняя строка", extra),
                        ]
                        for row, count in list(items.items())[:1]
                    )
                case["error"] += " · " + hint[:400]
        return result
    output = {}
    results = {}
    failed = set()
    logs = []
    previews = []
    explanations = {}
    start = time.monotonic()
    for stage in project["stages"]:
        sid = stage["id"]
        if failed.intersection(stage.get("depends_on", [])):
            failed.add(sid)
            continue
        inputs = {
            dest: project["assets"][ref[6:]]
            if ref.startswith("asset.")
            else output[ref]
            for dest, ref in stage["inputs"].items()
        }
        tests = [c for c in checks if c["stage"] == sid and not trial]
        duration = project["timeout"] - (time.monotonic() - start)
        if duration <= 0:
            raise HTTPException(408, "Время проекта истекло")
        body = dict(
            sources=sources,
            entry=stage["entry"],
            inputs=inputs,
            outputs=stage["outputs"],
            tests=tests,
            seed=project["seed"],
            http=project.get("http", []),
            trial=trial,
            runtime=project["runtime"],
        )
        if local:
            response = execute_local("project_worker.py", body, duration)
        else:
            response = execute_json(
                "project_worker.py",
                body,
                duration,
                project["runtime"],
            )
        if trial:
            previews.extend(response.get("previews", [])[: 10 - len(previews)])
            logs.append(sid + "\n" + str(response.get("log", ""))[:8000])
        if response.get("error"):
            failed.add(sid)
            logs.append(sid + " · " + str(response["error"])[:180])
            continue
        for name in stage["outputs"]:
            encoded = response["outputs"].get(name, "")
            if not encoded or len(b64decode(encoded, validate=True)) > 4 * 1024 * 1024:
                raise HTTPException(422, "Пустой или слишком большой выход стадии")
            output[f"stage.{sid}.{name}"] = encoded
        for c in tests:
            if c.get("public") and c["id"] in response.get("feedback", {}):
                explanations[c["id"]] = str(response["feedback"][c["id"]])[:500]
            points = response["results"].get(c["id"], 0)
            if type(points) in (float, int) and 0 <= points <= 1:
                results[c["id"]] = points
    outcome = verdict(checks, results)
    for case in outcome["cases"]:
        if case["case"] in explanations:
            case["error"] += " · " + explanations[case["case"]]
    return dict(
        outcome,
        previews=previews,
        log="\n".join(logs),
        seconds=round(time.monotonic() - start, 2),
    )
