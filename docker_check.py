"""Opt-in local smoke tests. Uses prepared Docker images only. No learner profile."""

import sys
import time
from pathlib import Path
import yaml
from app import images, compose_labs as labs, workshops, docker_runtime as dr

ROOT = Path(__file__).resolve().parent


def exercise(name, solution):
    result = workshops.evaluate(name, solution, "check")
    if result["result"] != "passed":
        raise ValueError(str(result)[:800])
    initial = workshops.catalog()[name]["initial"]
    bad = workshops.evaluate(name, initial, "check")
    if bad["result"] != "failed":
        raise ValueError("Ошибочный пример засчитан")
    return result.get("points", [])


def airflow():
    return exercise("airflow", (ROOT / "runtime/dag.py").read_text("utf8"))


def mlflow():
    code = workshops.catalog()["mlflow"]["initial"].split("    scores[depth]")[0]
    return exercise(
        "mlflow",
        code
        + """
    scores[depth]=roc_auc_score(yv,tree.predict_proba(Xv)[:,1])
    with mlflow.start_run():
        mlflow.log_param("max_depth",depth)
        mlflow.log_metric("roc_auc",scores[depth])
        joblib.dump(tree,"model.joblib")
        mlflow.log_artifact("model.joblib")
best_depth=max(scores,key=scores.get)
""",
    )


def http():
    code = workshops.catalog()["http"]["initial"].split("with urlopen")[0]
    return exercise(
        "http",
        code
        + """
for attempt in range(3):
    try:
        with urlopen(url,timeout=2) as r:
            values=json.load(r)["values"]
        break
    except HTTPError as exc:
        if exc.code!=503 or attempt==2: raise
mean=sum(values)/len(values)
print(mean)
""",
    )


def core():
    rules = dict(
        kind="calls",
        function="even",
        cases=[
            dict(
                bindings={"source": [4, -2, 4, 3]},
                calls=[dict(args=[{"ref": "source"}], save="res")],
                assertions=[
                    dict(left="res", op="eq", value=[4, -2, 4]),
                    dict(left="source", op="eq", value=[4, -2, 4, 3]),
                ],
            ),
            dict(
                calls=[dict(args=[[]], save="res")],
                assertions=[dict(left="res", op="eq", value=[])],
            ),
        ],
    )
    for answer, expected in [
        ("[i for i in x if i%2==0]", "passed"),
        ("list(filter(lambda i: i%2==0,x))", "passed"),
        ("sorted(set(x))", "failed"),
        ("[i for i in x if i%2==0] if x else None", "failed"),
        ("(x.pop(), x)[1]", "failed"),
    ]:
        result = dr.run_isolated("def even(x):return " + answer, rules)
        if result["result"] != expected:
            raise ValueError(str(result))


def freshness():
    # A25. Only through the regular Docker runtime, including the final check.
    marker = "/tmp/mltrainer-freshness"
    source = f"""from pathlib import Path
p=Path({marker!r})
if p.exists(): raise ValueError('leftover')
p.write_text('trial')
print('READY')"""
    for i in (1, 2):
        before = time.perf_counter()
        profile("core", source)
        print(f"  trial {i}: {time.perf_counter() - before:.3f} s")
    before = time.perf_counter()
    res = dr.run_isolated(
        f"from pathlib import Path\\ndef fresh(): return not Path({marker!r}).exists()",
        {
            "kind": "calls",
            "function": "fresh",
            "cases": [
                {
                    "calls": [{"args": [], "save": "r"}],
                    "assertions": [{"left": "r", "op": "eq", "value": True}],
                }
            ],
        },
    )
    print(f"  check: {time.perf_counter() - before:.3f} s")
    if res["result"] != "passed":
        raise ValueError("Остаточный файл или ошибка проверки")


def profile(name, code):
    result = dr.execute_json(
        "project_worker.py",
        dict(
            sources={"main.py": code},
            seed=0,
            entry="main.py",
            inputs={},
            outputs={},
            tests=[],
            trial=True,
        ),
        90,
        name,
    )
    if result.get("error") or "READY" not in result.get("log", ""):
        raise ValueError(str(result)[:400])


def ui(kind, points):
    try:
        data = labs.start(kind, points)
        print(data["url"], "· контейнер сообщил о готовности")
    finally:
        labs.stop(kind)


def main():
    report = images.probe()
    print(report)
    if report["engine"] != "linux":
        sys.exit("Не проверено. Запустите Docker Desktop в режиме Linux.")
    results = []

    def test(name, fn):
        print(name, flush=True)
        try:
            response = fn()
            print("  OK")
            results.append("OK")
            return response
        except Exception as e:
            results.append("FAIL")
            print("  ОШИБКА", getattr(e, "detail", str(e))[:1000])

    try:
        for name, status in report["profiles"].items():
            if status != "ready":
                print(name, "· пропущен, образ недоступен")
                results.append("SKIP")
                continue
            if name == "core":
                test("Функции и сохранность аргумента", core)
                test("Чистая среда и задержки", freshness)
                test("HTTP", http)
                for store in [False, True]:
                    test(
                        "Compose · " + ("том" if store else "готовность"),
                        lambda: labs.run(yaml.safe_dump(labs.template(store)), store),
                    )
            if name in ("airflow", "mlflow"):
                points = test(name, airflow if name == "airflow" else mlflow)
                test(name + " UI", lambda: ui(name, points))
            if name == "tabular":
                test(
                    name,
                    lambda: profile(
                        name,
                        "import sklearn, numpy,pandas,scipy,matplotlib,seaborn,openpyxl,pyarrow,pypdf,docx,PIL\nprint('READY')",
                    ),
                )
            if name == "torch-cpu":
                test(
                    name,
                    lambda: profile(
                        name,
                        "import torch\nassert not torch.cuda.is_available()\nprint('READY')",
                    ),
                )
    finally:
        labs.shutdown()
    print(
        "Успешно",
        results.count("OK"),
        "Ошибок",
        results.count("FAIL"),
        "Пропусков",
        results.count("SKIP"),
    )
    sys.exit(1 if "FAIL" in results else 2 if "SKIP" in results else 0)


if __name__ == "__main__":
    main()
