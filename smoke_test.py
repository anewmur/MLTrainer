"""Run with python smoke_test.py after installing dependencies."""

from contextlib import closing
import json
import re
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent


_token = ""


def request(path, body=None, expected=200):
    global _token
    req = Request(
        f"http://127.0.0.1:18763{path}",
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-MLTrainer": _token, "Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=3) as response:
            assert response.status == expected
            payload = response.read()
            if path == "/":
                _token = re.search(rb'name="ml-session" content="([^"]+)"', payload)[
                    1
                ].decode()
            return json.loads(payload) if path.startswith("/api") else payload
    except HTTPError as exc:
        payload = exc.read()
        assert exc.code == expected, payload
        return json.loads(payload)


def start(home):
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "18763",
        ],
        cwd=ROOT,
        env={
            **os.environ,
            "MLTRAINER_HOME": str(home),
            "MLTRAINER_PROFILE": str(home / "userdata"),
        },
    )
    try:
        for _ in range(60):
            if proc.poll() is not None:
                raise RuntimeError("Server exited")
            try:
                assert b"ML Trainer" in request("/")
                return proc
            except URLError:
                time.sleep(0.1)
        raise RuntimeError("Server did not start")
    except BaseException:
        proc.terminate()
        proc.wait(timeout=10)
        raise


def stop(proc):
    proc.terminate()
    proc.wait(timeout=10)



if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        shutil.copytree(ROOT / "fixtures", home / "courses")
        shutil.copytree(ROOT / "livecoding", home / "livecoding")
        (home / "courses/ML-Engineer/chart.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><defs/><style/><clipPath/></svg>')
        (home / "courses/ML-Engineer/bad.svg").write_text('<svg onload="bad()"/>')
        server = start(home)
        try:
            live = "/api/livecoding"
            initial = request(live+"/start",{"day_id":"a"})
            assert len(initial["plan"]["problem_ids"]) == 5
            pid = initial["plan"]["problem_ids"][0]
            assert all("solution" not in p and "check" not in p for p in initial["problems"])
            request(live+"/settings", {"daily_target":8})
            request(live+"/settings", {"daily_target":0}, expected=422)
            assert len(request(live+"/add?day_id=a",{})["plan"]["problem_ids"])==6
            path = live+"/"+pid
            request(path+"/draft", {"code":"pass","notes":"ok"})
            p = next(p for p in request(live)["problems"] if p["id"]==pid)
            assert p["last_code"]=="pass" and p["notes"]=="ok" and p["attempts"]==0
            assert "solution" in request(path+"/solution", {})
            assert next(p for p in request(path+"/reset", {})["problems"] if p["id"]==pid)["last_code"] is None
            assert b"clipPath" in urlopen("http://127.0.0.1:18763/api/media/chart.svg").read()
            request("/api/media/missing.svg",expected=404)
            request("/api/media/course.yaml", expected=404)
            course = request("/api/day/open", {})
            assert course["days"][0]["progress"] == 0
            public = json.dumps(course)
            assert all(
                field not in public
                for field in (
                    '"correct"',
                    '"solution"',
                    '"check"',
                    "defaults-delayed-control",
                )
            )
            assert [s["minutes_total"] for s in course["days"][0]["sections"]] == [
                15,
                7,
                75,
                78,
                85,
                40,
            ]
            assert request(
                "/api/item/defaults-delayed-control",
                {"revision": 1, "answer": "test"},
                expected=409,
            )["detail"]
            request("/api/item/default-choice", {"revision": 1, "answer": ["call"]})
            assert len(request("/api/errors")) == 1
            course = request(
                "/api/item/default-choice", {"revision": 1, "answer": ["def"]}
            )
            assert course["days"][0]["progress"] == 1.4
            request(
                "/api/item/identity-predict",
                {"revision": 1, "answer": ["1"]},
                expected=422,
            )
            assert len(request("/api/errors")) == 1
            course = request(
                "/api/item/default-fix", {"revision": 1, "answer": "def draft(): pass"}
            )
            assert course["days"][0]["progress"] == 1.4
            saved = next(
                task
                for section in course["days"][0]["sections"]
                for block in section["blocks"]
                for task in block.get("tasks", [])
                if task["id"] == "default-fix"
            )
            assert saved["state"]["status"] == "pending_review"
            assert saved["state"]["score"] is None
            source = home / "courses/ML-Engineer/day-01/01-python.md"
            original = source.read_text(encoding="utf-8")
            invalid_sources = (
                (
                    original.replace(
                        "explanation: Объект появляется при выполнении def и переиспользуется.\n",
                        "",
                    ),
                    "explanation",
                ),
                (
                    original.replace(
                        "        - {args: [a], save: first}", "        - {args: [a]}"
                    ),
                    "calls[1]",
                ),
                (
                    original.replace(
                        "        - {op: is, left: result, right: external}",
                        "        - {op: is, left: result}",
                    ),
                    ".right",
                ),
                (original.replace("rubric:\n", "rubric: bad\nold_rubric:\n"), "rubric"),
            )
            for invalid, field in invalid_sources:
                assert invalid != original
                source.write_text(invalid, encoding="utf-8")
                error = request("/api/reload", {}, expected=422)["detail"]
                assert "01-python.md" in error and field in error, error
                assert request("/api/course")["days"][0]["progress"] == 1.4
            practice = original.split("id: default-choice\n", 1)[1].split("\n~~~", 1)[0]
            reserve = practice.replace("docs-default-values", "a-fresh-reserve")
            source.write_text(
                original
                + "\n~~~ml\nkind: task\nid: default-reserve\n"
                + reserve
                + "\n~~~\n",
                encoding="utf-8",
            )
            reloaded = request("/api/reload", {})
            assert reloaded["days"][0]["progress"] == 1.4
            assert "default-reserve" not in json.dumps(reloaded)
            source.write_text(
                "~~~ml\nkind: unsupported\nid: broken\n~~~\n", encoding="utf-8"
            )
            request("/api/reload", {}, expected=422)
        finally:
            stop(server)
        server = start(home)
        try:
            assert request("/api/course")["days"][0]["progress"] == 1.4
            assert len(request("/api/errors")) == 1
        finally:
            stop(server)
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        shutil.copytree(ROOT / "fixtures", home / "courses")
        server = start(home)
        try:
            request("/api/day/open", {})
            request("/api/exam/start", {}, expected=409)
            request("/api/item/identity-predict", {"revision": 1, "answer": "1"})
            assert request("/api/control")["next_at"]
            with closing(sqlite3.connect(home / "userdata/progress.sqlite")) as db, db:
                db.execute(
                    "UPDATE practice_clock SET completed_at=datetime('now', '-71 hours')"
                )
            request("/api/exam/start", {}, expected=409)
            with closing(sqlite3.connect(home / "userdata/progress.sqlite")) as db, db:
                db.execute(
                    "UPDATE practice_clock SET completed_at=datetime('now', '-72 hours')"
                )
            before = request("/api/course")["days"][0]["progress"]
            session = request("/api/exam/start", {"count":1})
            assert session["batch"] and len(session["questions"]) == 1
            request(
                "/api/item/identity-predict",
                {"revision": 1, "answer": "1"},
                expected=409,
            )
        finally:
            stop(server)
        server = start(home)
        try:
            assert request("/api/control")["session"]["id"] == session["id"]
            path = f"/api/exam/{session['id']}"
            request(path+"/draft", {"index":0,"answer":["3 2 3"]}, expected=422)
            request(path+"/draft", {"index":0,"answer":"1 1 1"})
            result = request(path+"/finish?action=submit", {})
            assert result["results"][0]["score"] == 0
            request(path+"/finish?action=submit", {}, expected=409)
            request("/api/exam/start", {}, expected=409)
            assert request("/api/course")["days"][0]["progress"] == before
            with closing(sqlite3.connect(home / "userdata/progress.sqlite")) as db, db:
                assert db.execute(
                    "SELECT mode, hints_used, skill FROM attempts WHERE mode='control'"
                ).fetchall() == [("control", 0, "identity")]
        finally:
            stop(server)
    # Never run code from the course on the host. A developer-owned fixture only.
    from app.check_worker import check
    from app.docker_runtime import _bounded_run

    rules = {
        "function": "f",
        "cases": [
            {
                "calls": [{"args": [1], "save": "a"}],
                "assertions": [{"left": "a", "op": "eq", "value": 2}],
            }
        ],
    }
    assert check({"source": "def f(x): return x+1", "check": rules})[0]["passed"]
    assert not check({"source": "def f(x): return x", "check": rules})[0]["passed"]
    status, _, timed_out, limited = _bounded_run(
        [sys.executable, "-c", "print('x' * 300000)"], b""
    )
    assert limited and not timed_out
    print("Smoke test passed")
