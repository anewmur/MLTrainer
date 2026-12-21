from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import json, yaml, sqlite3
from fastapi import HTTPException
from app import (
    main,
    projects,
    workshops,
    compose_labs as labs,
    docker_runtime as dr,
    images,
    extras,
)
from test_step4 import route

IMAGE = "sha256:" + "a" * 64


class WorkshopTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        replacement=patch.multiple(main,DB=self.root/"progress.sqlite",COURSE=Path(__file__).parent/"fixtures/ML-Engineer")
        replacement.start()
        self.addCleanup(replacement.stop)
        main.open_day()

    def test_examples(self):
        for name, store in [("compose", False), ("volume", True)]:
            answer = workshops.catalog()[name]["initial"]
            result = labs.check(answer, store)
            self.assertEqual(len([r for r in result["cases"] if not r["passed"]]), 3)
            good = yaml.safe_dump(labs.template(store))
            self.assertEqual(labs.check(good, store)["result"], "passed")
            plan = labs.compile_plan(IMAGE, labs.validate(good, store)[1], store)
            self.assertTrue(plan["networks"]["default"]["internal"])
            for service in plan["services"].values():
                self.assertTrue(service["read_only"])
                self.assertNotIn("ports", service)
                self.assertEqual(service["image"], IMAGE)
                self.assertEqual(service["pull_policy"], "never")

    def test_shape_errors_never_invoke_cli(self):
        sample = labs.template(False)
        sample["services"]["trainer"]["privileged"] = True
        with patch.object(labs, "compose") as cli:
            for text in [
                "services: [",
                "a: 1\na: 2",
                "x: &x [*x]",
                "!!python/object:fake {}",
                "services: null",
                yaml.safe_dump(sample),
            ]:
                self.assertEqual(labs.run(text, False)["result"], "failed")
            cli.assert_not_called()

    def test_clean_after_failure_and_success(self):
        for success in [True, False]:
            args = []

            def run(d, n, plan, *opts, **kw):
                args.append(opts[0])
                if opts[0] == "up" and not success:
                    raise HTTPException(503, "unavailable")
                return "MEAN=5.0\nSAVED=5.0"

            with (
                patch.object(images, "require", return_value=("docker", IMAGE)),
                patch.object(labs, "compose", side_effect=run),
            ):
                text = yaml.safe_dump(labs.template(True))
                if success:
                    self.assertEqual(labs.run(text, True)["mode"], "live")
                else:
                    self.assertRaises(HTTPException, labs.run, text, True)
            self.assertEqual(args[-1], "down")
            self.assertFalse(dr.RUN_LOCK.locked())
            self.assertFalse(dr.ACTIVE)

    def test_no_docker_no_attempt(self):
        with patch.object(images.shutil, "which", return_value=None):
            for name in ("airflow", "mlflow", "http"):
                with self.assertRaises(HTTPException) as ex:
                    route("/api/workshops/{kind}/{action}")(
                        name, "check", workshops.Work(answer="raise RuntimeError")
                    )
                self.assertEqual(ex.exception.status_code, 503)
            self.assertFalse(images.probe()["cli"])
            self.assertFalse(route("/api/workshops")()["history"])

    def test_fresh_profile_and_history(self):
        check = route("/api/workshops/{kind}/{action}")
        work = workshops.Work(answer=yaml.safe_dump(labs.template(False)))
        check("compose", "trial", work)
        self.assertFalse(route("/api/workshops")()["history"])
        check("compose", "check", work)
        self.assertEqual(len(route("/api/workshops")()["history"]), 1)
        self.assertFalse(route("/api/study")()["history"])
        with patch.object(extras, "available", side_effect=HTTPException(409)):
            self.assertRaises(HTTPException, check, "compose", "check", work)

    def test_stand_contract(self):
        with (
            patch.object(images, "require", return_value=("docker", IMAGE)),
            patch.object(labs, "compose", return_value="") as cmd,
            patch.object(labs, "Timer"),
        ):
            try:
                view = labs.start("mlflow", [[2, 0.8]])
                self.assertEqual(view["url"], "http://127.0.0.1:18766")
                service = cmd.call_args.args[2]["services"]["ui"]
                self.assertEqual(service["ports"], ["127.0.0.1:18766:8080"])
                self.assertEqual(
                    json.loads(service["environment"]["LAB_POINTS"]), [[2, 0.8]]
                )
                self.assertNotIn("volumes", service)
                self.assertRaises(HTTPException, labs.start, "unknown")
            finally:
                labs.stop("mlflow")
            self.assertNotIn("mlflow", labs.OPEN)

    def test_limits_and_no_mounts(self):
        with (
            patch.object(images, "require", return_value=("docker", IMAGE)),
            patch.object(dr, "_cleanup") as cleanup,
            patch.object(
                dr, "_bounded_run", return_value=(0, [b"{}", b""], False, False)
            ) as cli,
        ):
            dr.execute_json("project_worker.py", {}, 180, "airflow")
            command = cli.call_args.args[0]
            for option in (
                "--network=none",
                "--user=65534:65534",
                "--pull=never",
                "--read-only",
                "--cap-drop=ALL",
                "--memory=4g",
                "--pids-limit=128",
                "--cpus=2",
            ):
                self.assertIn(option, command)
            self.assertFalse(
                {"--mount", "--privileged", "--volume", "-v"} & set(command)
            )
            cleanup.assert_called_once()
            cli.return_value = (1, [b"", b""], True, False)
            self.assertRaises(HTTPException, dr.execute_json, "check_worker.py", {})
            self.assertEqual(cleanup.call_count, 2)

    def test_migration(self):
        main.submit("default-choice", main.Submission(answer=["call"], revision=1))
        route("/api/note/{item}")("default-fix@1", extras.Note(draft="unfinished"))
        db = sqlite3.connect(main.DB)
        db.execute("DROP TABLE lab_attempts")
        db.execute("PRAGMA user_version=0")
        db.commit()
        db.close()
        with main.database(): pass
        main.course_data()
        self.assertEqual(
            len(list((self.root / "backups").glob("before-11-*.sqlite"))), 1
        )
        self.assertEqual(
            route("/api/study")()["notes"]["default-fix@1"]["draft"], "unfinished"
        )
        self.assertEqual(len(route("/api/study")()["history"]), 1)

    def test_sql_duplicates(self):
        p = {
            "initial": {"q.sql": ""},
            "checks": [
                dict(
                    kind="sql",
                    test=dict(expected_rows=[[1], [1], [2]], ordered=False),
                    points=100,
                    id="rows",
                    public=True,
                )
            ],
        }
        a = json.dumps(p["initial"])
        self.assertIn(
            "Не хватает", projects.run(p, a, [[[1], [2]]])["cases"][0]["error"]
        )
        self.assertEqual(projects.run(p, a, [[[2], [1], [1]]])["result"], "passed")

    def test_keep_only_metrics(self):
        with patch.object(
            dr,
            "execute_json",
            return_value=dict(results={"runs": 1}, points=[[2, "unexpected"]]),
        ) as cli:
            result = workshops.evaluate("mlflow", "pass", "check")
            self.assertFalse(result["points"])
            self.assertEqual(cli.call_args.args[3], "mlflow")
            self.assertEqual(cli.call_args.args[1]["sources"], {"train.py": "pass"})
