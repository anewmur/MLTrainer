"""Only invoked inside a Linux container. No host paths or environment passed through."""

import base64
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import math
import os
from pathlib import Path
import random
import runpy
import shutil
import stat
import sys
import tempfile, traceback, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class BoundedLog(io.StringIO):
    def write(self, text):
        remaining = 65536 - self.tell()
        if remaining > 0:
            super().write(text[:remaining])
            if len(text) > remaining:
                super().write("\n[Вывод сокращён]")
        return len(text)


def fixture(routes, request_log):
    queue = {(r["method"], r["path"]): list(r["responses"]) for r in routes}

    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            seq = queue.get((self.command, self.path))
            if not seq:
                return self.send_error(404)
            answer = seq.pop(0) if len(seq) > 1 else seq[0]
            time.sleep(answer.get("delay_ms", 0) / 1000)
            request_log.append(answer["status"])
            self.send_response(answer["status"])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(answer.get("json")).encode())

        do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = respond

    service = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    os.environ["TRAINER_HTTP"] = f"http://127.0.0.1:{service.server_port}"
    threading.Thread(target=service.serve_forever, daemon=True).start()


def previews(root):
    views = []
    remaining = 4000000
    for p in (root / "out").iterdir():
        if len(views) >= 10:
            break
        if p.is_symlink() or not p.is_file() or p.stat().st_size > remaining:
            continue
        if p.suffix.lower() not in {".png", ".json", ".csv", ".txt"}:
            continue
        data = p.read_bytes()
        remaining -= len(data)
        if p.suffix.lower() == ".png":
            if data.startswith(b"\x89PNG\r\n\x1a\n"):
                views.append(dict(name=p.name, png=base64.b64encode(data).decode()))
        else:
            views.append(dict(name=p.name, text=data[:16000].decode("utf8", "replace")))
    return views


def matches(actual, expected, rule):
    if isinstance(rule, dict) and rule.get("kind") in {"float", "approx"}:
        return math.isclose(
            actual,
            expected,
            abs_tol=rule.get("atol", 1e-8),
            rel_tol=rule.get("rtol", 1e-5),
        )
    return actual == expected


def execute(req):
    log = BoundedLog()
    result = dict(outputs={}, results={}, feedback={})
    root = None
    start_dir = os.getcwd()
    try:
        with redirect_stdout(log), redirect_stderr(log):
            try:
                root = Path(tempfile.mkdtemp())
                os.chdir(root)
                os.environ["HOME"] = str(root)
                sys.path.insert(0, str(root))
                random.seed(req["seed"])
                for name, source in req["sources"].items():
                    path = root / name
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_text(source, encoding="utf-8")
                for name, value in req["inputs"].items():
                    path = root / name
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_bytes(base64.b64decode(value))
                    path.chmod(0o444)
                (root / "out").mkdir(exist_ok=True)
                request_log = []
                if req.get("http"):
                    fixture(req["http"], request_log)
                if req.get("runtime") == "airflow":
                    import subprocess

                    os.environ["AIRFLOW_HOME"] = str(root / "airflow")
                    init = subprocess.run(
                        [sys.executable, "-m", "airflow", "db", "migrate"],
                        capture_output=True,
                        timeout=60,
                    )
                    if init.returncode:
                        return dict(
                            infra="Airflow db migrate: "
                            + init.stderr.decode(errors="replace")[-260:]
                        )
                if req.get("runtime") == "mlflow":
                    os.environ["MLFLOW_TRACKING_URI"] = "sqlite:///" + str(
                        root / "mlflow.db"
                    )
                sys.argv = [req["entry"]]
                scope = runpy.run_path(req["entry"], run_name="__main__")
                if "workshop" in req:
                    helper = {}
                    exec(compile(req["verifier"], "lab_checks.py", "exec"), helper)
                    result.update(
                        helper["assess"](req["workshop"], scope, request_log, req["trial"])
                    )
                if req.get("trial"):
                    result["previews"] = previews(root)
                for name, rel in req["outputs"].items():
                    path = root / rel
                    if (
                        path.resolve() != path
                        or not path.is_file()
                        or path.stat().st_size > 4194304
                    ):
                        raise ValueError(f"Недоступен выход {name}")
                    result["outputs"][name] = base64.b64encode(path.read_bytes()).decode()
                for rule in req["tests"]:
                    cid = rule["id"]
                    test = rule["test"]
                    try:
                        if rule["kind"] == "io":
                            f = scope[test["function"]]
                            count = 0
                            for case in test["cases"]:
                                actual = f(*case.get("args", []), **case.get("kwargs", {}))
                                if matches(
                                    actual, case["expected"], test.get("comparator")
                                ):
                                    count += 1
                                elif rule.get("public"):
                                    result["feedback"].setdefault(
                                        cid,
                                        f"Вход {case.get('args', [])!r}. Ожидалось {case['expected']!r}, получено {actual!r}"[
                                            :450
                                        ],
                                    )
                            result["results"][cid] = count / len(test["cases"])
                        elif rule["kind"] == "pytest":
                            import pytest

                            class Counts:
                                total = passed = 0

                                def pytest_collection_finish(self, session):
                                    self.total = len(session.items)

                                def pytest_runtest_logreport(self, report):
                                    if report.when == "call" and report.passed:
                                        self.passed += 1

                            stats = Counts()
                            file = root / f"_trainer_check_{len(result['results'])}.py"
                            file.write_text(test, encoding="utf-8")
                            status = pytest.main(
                                [str(file), "-q", "-p", "no:cacheprovider"], plugins=[stats]
                            )
                            if status not in (0, 1) or not stats.total:
                                return dict(
                                    infra="pytest не смог собрать проверки. Проверьте зависимости и файлы тестов."
                                )
                            result["results"][cid] = (
                                stats.passed / max(1, stats.total)
                                if status in (0, 1)
                                else 0
                            )
                            file.unlink(missing_ok=True)
                    except Exception:
                        result["results"][cid] = 0
            except BaseException as exc:
                if req.get("trial"):
                    traceback.print_exc(file=log, limit=8)
                result["error"] = type(exc).__name__ + ": " + str(exc)[:160]
        result["log"] = log.getvalue()[-8000:] if req.get("trial") else ""
        return result
    finally:
        if root is not None:
            try:
                os.chdir(start_dir)
                for p in [root, *root.rglob("*")]:
                    try:
                        os.chmod(p, stat.S_IWRITE | stat.S_IREAD | (stat.S_IEXEC if p.is_dir() else 0))
                    except OSError:
                        pass
                shutil.rmtree(root, ignore_errors=True)
            except OSError:
                pass


if __name__ == "__main__":
    # Third-party libraries can write directly to fd 1. Reserve a clean protocol channel.
    channel = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    print(json.dumps(execute(json.load(sys.stdin))), file=channel, flush=True)
