"""Step 11.4 contracts: local Livecoding runtime and course code fallback without Docker."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from app import docker_runtime as dr, images, livecoding as lc, main, workshops


def route(path):
    def walk(routes):
        for r in routes:
            if getattr(r, "path", None) == path:
                return r.endpoint
            sub = getattr(r, "original_router", None)
            if sub is not None:
                found = walk(sub.routes)
                if found is not None:
                    return found
        return None
    found = walk(main.app.routes)
    if found is None:
        raise LookupError(path)
    return found


class Step114Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.object(main, "DB", Path(tmp.name) / "progress.sqlite")
        env.start()
        self.addCleanup(env.stop)
        main.open_day()
        self.bank = lc.get_bank(main.ROOT / "livecoding" / "bank.yaml")

    def _find_practice_code_task(self):
        tasks = main.snapshot()["tasks"]
        for tid, task in tasks.items():
            if (
                task.get("type") == "code"
                and task.get("pool") == "practice"
                and "project" not in task
                and isinstance(task.get("check"), dict)
            ):
                return tid, task
        self.skipTest("Нет курсовой practice code-задачи с check")

    def test_livecoding_always_local(self):
        pid, problem = next(iter(self.bank.items()))
        with (
            patch.object(images.shutil, "which", return_value=None),
            patch.object(
                images, "require", side_effect=HTTPException(503, "Docker недоступен")
            ),
        ):
            verdict = dr.run_isolated(
                problem["solution"], problem["check"], local=True
            )
            self.assertEqual(verdict["result"], "passed")

            verdict = dr.run_isolated(
                problem["starter"], problem["check"], local=True
            )
            self.assertEqual(verdict["result"], "failed")

            with self.assertRaises(HTTPException) as ex:
                dr.execute_local(
                    "check_worker.py",
                    {
                        "source": "while True:\n    pass\n",
                        "check": problem["check"],
                    },
                    timeout=1,
                )
            self.assertEqual(ex.exception.status_code, 408)

            with self.assertRaises(HTTPException) as ex:
                dr.run_isolated(
                    "print('x' * 300000)\n",
                    problem["check"],
                    local=True,
                )
            self.assertEqual(ex.exception.status_code, 408)

            trial = route("/api/livecoding/{problem_id}/trial")(
                pid, lc.Draft(code="print('hello-trial')")
            )
            check = route("/api/livecoding/{problem_id}/check")(
                pid, lc.Draft(code=problem["solution"])
            )
        self.assertIn("hello-trial", json.dumps(trial, ensure_ascii=False))
        self.assertEqual(check["verdict"]["result"], "passed")

    def test_code_fallback_missing_docker(self):
        tid, task = self._find_practice_code_task()
        rules = task["check"]
        source = task.get("starter") or "def f():\n    return 0\n"
        with patch.object(images.shutil, "which", return_value=None):
            verdict = dr.run_isolated(source, rules)
            self.assertEqual(len(verdict["cases"]), len(rules["cases"]))
            self.assertIn(verdict["result"], ("passed", "failed"))

            submission = main.CodeSubmission(
                answer=source, revision=task["revision"]
            )
            check_result = route("/api/code/{item_id}/check")(tid, submission)
            self.assertIn("verdict", check_result)
            self.assertEqual(
                len(check_result["verdict"]["cases"]), len(rules["cases"])
            )

            trial = route("/api/code/{item_id}/trial")(
                tid,
                main.CodeSubmission(
                    answer="print('course-trial-ok')", revision=task["revision"]
                ),
            )
            self.assertIn("course-trial-ok", json.dumps(trial, ensure_ascii=False))

    def test_code_fallback_daemon_error(self):
        image = "sha256:" + "a" * 64
        rules = {
            "function": "f",
            "cases": [
                {
                    "calls": [{"args": [], "save": "r"}],
                    "assertions": [{"op": "eq", "left": "r", "value": 1}],
                }
            ],
        }
        payload = {"source": "def f():\n    return 1\n", "check": rules}
        original = dr._bounded_run
        commands = []

        def fake(
            command,
            payload,
            timeout=dr.CHECK_TIMEOUT,
            limit=dr.OUTPUT_LIMIT,
            env=None,
            cwd=None,
            on_start=None,
        ):
            commands.append(list(command))
            if command and command[0] == "docker":
                return (
                    1,
                    [
                        b"",
                        b"Cannot connect to the Docker daemon at unix:///var/run/docker.sock",
                    ],
                    False,
                    False,
                )
            return original(
                command, payload, timeout, limit, env=env, cwd=cwd, on_start=on_start
            )

        with (
            patch.object(images, "require", return_value=("docker", image)),
            patch.object(dr, "_cleanup") as cleanup,
            patch.object(dr, "_bounded_run", side_effect=fake),
        ):
            response = dr.execute_json("check_worker.py", payload)
        self.assertEqual(response, [{"case": 1, "passed": True}])
        self.assertEqual(len(commands), 2)
        self.assertEqual(commands[0][0], "docker")
        self.assertEqual(commands[1][0], sys.executable)
        cleanup.assert_called_once()

    def test_workshop_no_fallback(self):
        with patch.object(images.shutil, "which", return_value=None):
            with self.assertRaises(HTTPException) as ex:
                route("/api/workshops/{kind}/{action}")(
                    "airflow",
                    "check",
                    workshops.Work(answer="raise RuntimeError"),
                )
            self.assertEqual(ex.exception.status_code, 503)
        with patch.object(
            images, "require", side_effect=HTTPException(503, "no docker")
        ):
            for body, runtime in (
                ({"workshop": "airflow"}, "python"),
                ({}, "airflow"),
                ({}, "mlflow"),
            ):
                with self.subTest(body=body, runtime=runtime):
                    with self.assertRaises(HTTPException) as ex:
                        dr.execute_json("project_worker.py", body, 30, runtime)
                    self.assertEqual(ex.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
