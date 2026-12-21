"""Regression tests. No real API key, network, Docker or executable course content."""

from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from fastapi import HTTPException
import copy
import json
import sqlite3

from app import main, control, extras, study, assistant_api as ai, projects
from launch import backup


def route(url):
    return next(r.endpoint for r in main.app.routes if getattr(r,"path",None) == url)


class StudyTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        replacement = patch.multiple(main, DB=self.folder/"progress.sqlite", COURSE=Path(__file__).parent/"fixtures/ML-Engineer")
        replacement.start()
        self.addCleanup(replacement.stop)
        self.course = main.open_day()

    def test_scales(self):
        now = datetime.now(timezone.utc)
        profile = {"single": dict(weight=100, k=4, h=1)}

        def score(outcomes):
            rows = [
                dict(
                    family=str(i),
                    type="single",
                    mode="practice",
                    options=4,
                    score=s,
                    factor=1,
                    pending=False,
                )
                for i, s in enumerate(outcomes)
            ]
            return study.summarize(rows, profile, now)

        self.assertEqual(score([])["status"], "Нет данных")
        self.assertEqual(score([1, 0, 0, 0])["m"], 0)
        self.assertEqual(score([1, 1, 1, 0])["m"], 66.7)
        self.assertEqual(score([1])["d"], 25)
        record = dict(
            family="abc",
            type="single",
            mode="control",
            options=4,
            score=1,
            clean=True,
            at=now.isoformat(),
            factor=1,
            pending=False,
        )

        def after(n):
            return study.summarize([record], profile, now + timedelta(days=n))

        self.assertEqual(after(30)["c"], after(31)["c"])
        self.assertEqual(after(60)["r"], 50)
        self.assertGreater(after(30)["r"], after(31)["r"])

    def test_first_and_backup(self):
        for option in ("call", "def"):
            main.submit("default-choice", main.Submission(answer=[option], revision=1))
        state = route("/api/study")()
        self.assertEqual(len(state["history"]), 2)
        self.assertEqual(
            next(x for x in state["stats"] if x["id"] == "defaults")["m"], 0
        )
        backup(self.folder)
        backup(self.folder)
        copies = list((self.folder / "backups").glob("*.sqlite"))
        self.assertEqual(len(copies), 1)
        db = sqlite3.connect(copies[0])
        self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], 2)
        db.close()

    def test_assistant(self):
        route("/api/ai/settings")(ai.Config(enabled=True))
        text = "Это «не» одно и то же.\nif x is None:"
        main.submit("collections-cost", main.Submission(answer=text, revision=1))
        aid = route("/api/study")()["history"][0]["aid"]
        req = extras.Question(item="collections-cost", kind="grade", attempt=aid)
        preview = route("/api/ai/preview")(req)
        fragments = json.loads(preview["messages"][-1]["content"])
        self.assertEqual(fragments["fragments"]["p2"], text.splitlines()[1])
        reply = dict(
            attempt_id=fragments["attempt_id"],
            rubric_revision=fragments["rubric_revision"],
            contradictions=[],
            items=[
                dict(id=c["id"], reason="Разбор", fraction=1, evidence_ids=["p1"])
                for c in fragments["criteria"]
            ],
            needs_review=False,
            feedback="Принято",
        )
        bad = copy.deepcopy(reply)
        bad["items"][0]["evidence_ids"] = ["p3"]
        with patch.object(ai, "send", return_value=(json.dumps(bad), {})):
            result = route("/api/ai/send")(req)
            self.assertIn("warning", result)
            self.assertEqual(result["reply"], json.dumps(bad))
        self.assertTrue(route("/api/study")()["history"][0]["pending"])
        with patch.object(ai, "send", return_value=(json.dumps(reply), {})) as send:
            route("/api/ai/send")(req)
            with self.assertRaises(HTTPException):
                route("/api/ai/send")(req)
            send.assert_called_once()
        last = route("/api/study")()["history"][0]
        self.assertEqual(last["score"], 1)
        self.assertEqual(last["review"]["items"][0]["quotes"], [text.splitlines()[0]])
        with patch.object(ai, "send", return_value=("ok", {})):
            for kind, factor in [("reference", 1), ("help", 0.25)]:
                q = extras.Question(item="default-choice", question="def?", kind=kind)
                p = route("/api/ai/preview")(q)
                self.assertEqual(
                    "condition" in json.loads(p["messages"][-1]["content"]),
                    kind == "help",
                )
                route("/api/ai/send")(q)
                main.submit(
                    "default-choice", main.Submission(answer=["def"], revision=1)
                )
                self.assertEqual(route("/api/study")()["history"][0]["factor"], factor)

    def test_delay_and_frozen_control(self):
        with main.database() as conn:
            data = main.cached(conn)
            task = copy.deepcopy(data["tasks"]["identity-written"])
            task.update(id="a-frozen", pool="control", family="frozen")
            data["tasks"][task["id"]] = task
            control.record_practice(conn, "identity")
            now = control.utcnow()
            self.assertFalse(
                control.eligible_tasks(conn, data, now + timedelta(hours=71))[0]
            )
            self.assertTrue(
                control.eligible_tasks(conn, data, now + timedelta(hours=73))[0]
            )
            conn.execute(
                "UPDATE practice_clock SET completed_at=datetime('now','-73 hours')"
            )
            from app import exam
            session = exam.begin(conn, data, exam.Plan(types=["written"]))
            del data["tasks"]["a-frozen"]
            exam.edit(conn, session["id"], exam.Edit(index=0,answer="Ответ"))
            exam.finish(conn, session["id"], "submit")
            pending = exam.overview(conn, data)["pending"][0]
            self.assertEqual(pending["item"], "a-frozen")
            req = extras.Question(item="a-frozen", kind="grade", attempt=pending["aid"])
            self.assertEqual(ai.prepare(conn, data, req)[1]["criteria"], task["rubric"])

    def test_project_contract(self):
        import yaml

        root = self.folder
        (root / "starter").mkdir()
        for name in ("train.py", "infer.py"):
            (root / "starter" / name).write_text("# test", encoding="utf-8")
        for name in ("train", "test"):
            (root / name).write_text(name, encoding="utf-8")
        (root / "test.yaml").write_text(
            "function: predict\ncases: [{args: [1], expected: 2}]"
        )
        manifest = dict(
            schema=1,
            runtime="sklearn",
            starter="starter",
            assets={"train": "train", "test": "test"},
            stages=[
                dict(
                    id="train",
                    entry="train.py",
                    inputs={"data": "asset.train"},
                    outputs={"model": "out/model.bin"},
                ),
                dict(
                    id="infer",
                    entry="infer.py",
                    depends_on=["train"],
                    inputs={"data": "asset.test", "model": "stage.train.model"},
                    outputs={},
                ),
            ],
            checks=[
                dict(
                    id="predict",
                    points=100,
                    kind="io",
                    stage="infer",
                    file="test.yaml",
                    critical=True,
                )
            ],
        )

        def load():
            (root / "project.yaml").write_text(yaml.safe_dump(manifest))
            node = {"project_path": "project.yaml"}
            projects.load_task(node, root)
            return node

        node = load()
        self.assertNotIn("test.yaml", node["starter"])
        with patch(
            "app.docker_runtime.execute_json",
            side_effect=[
                dict(outputs={"model": "YQ=="}, results={}),
                dict(outputs={}, results={"predict": 1}),
            ],
        ) as mock:
            self.assertEqual(projects.run(node["project"], node["starter"])["score"], 1)
            first, second = [call.args[1] for call in mock.call_args_list]
            self.assertEqual(first["inputs"], {"data": "dHJhaW4="})
            self.assertEqual(second["inputs"], {"data": "dGVzdA==", "model": "YQ=="})
        manifest["stages"][1]["depends_on"] = []
        with self.assertRaises(ValueError):
            load()
        with self.assertRaises(ValueError):
            projects.local(root, "../other")


if __name__ == "__main__":
    import unittest

    unittest.main()
