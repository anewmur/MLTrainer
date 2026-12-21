"""Acceptance fixtures. Only disposable folders and inert model/runner doubles."""

from contextlib import closing
from datetime import timedelta
import json
from pathlib import Path
import sqlite3
import sys
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import yaml
from fastapi import HTTPException
from app import main, exam, study, control, assistant_api
from launch import single_instance
from test_step4 import route
from test_step7 import response, usage
from app import extras


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True), "utf8")


def build(root, days=1, count=50):
    put(
        root / "course.yaml",
        dict(
            schema=1,
            id="audit",
            title="Audit",
            skills=[
                dict(
                    id="skill",
                    revision=1,
                    title="Test",
                    profile=dict(
                        single=dict(weight=10, k=6, h=2),
                        written=dict(weight=90, k=2, h=1),
                    ),
                )
            ],
        ),
    )
    for day in range(days):
        folder = root / f"day-{day}"
        put(
            folder / "chapter.yaml",
            dict(
                id=f"day-{day}",
                revision=1,
                order=day + 1,
                title=f"Day {day}",
                sections=[
                    dict(id=f"part-{day}", title=f"Section {day}", file="lesson.md")
                ],
            ),
        )
        body = dict(
            kind="slot",
            id=f"work-{day}",
            quota=5,
            minutes=10,
            type="single",
            difficulty=1,
            pool="practice",
            skill="skill",
        )
        (folder / "lesson.md").write_text(
            "~~~ml\n" + yaml.safe_dump(body) + "~~~\n", "utf8"
        )
    bank = [
        dict(
            id=f"q-{i}",
            revision=1,
            prompt=f"Example {i}",
            type="single",
            family=f"group-{i}",
            difficulty=1,
            pool="practice",
            skill="skill",
            correct=["a"],
            explanation="PRIVATE-FEEDBACK",
            options=[dict(id=k, text=k) for k in "abc"],
        )
        for i in range(count)
    ]
    put(root / "day-0" / "bank" / "items.yaml", bank)


def tasks(data, day=0):
    return data["days"][day]["sections"][0]["blocks"][0]["tasks"]


def submit(t, correct=True):
    return main.submit(
        t["id"],
        main.Submission(
            revision=1, issue_id=t["issue_id"], answer=["a" if correct else "b"]
        ),
    )


class Acceptance(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.root = home / "course"
        self.day = self.root / "day-0"
        build(self.root)
        env = patch.multiple(
            main, COURSE=self.root, DB=home / "userdata" / "progress.sqlite"
        )
        env.start()
        self.addCleanup(env.stop)
        self.course = main.open_day()

    def test_A01_A22(self):
        one = tasks(self.course)[0]
        submit(one)
        build(self.root, days=2)
        (self.day / "lesson.md").rename(self.day / "renamed.md")
        meta = self.day / "chapter.yaml"
        meta.write_text(
            meta.read_text("utf8").replace("lesson.md", "renamed.md"), "utf8"
        )
        view = main.reload_course()
        self.assertEqual([d["progress"] for d in view["days"]], [20, 0])
        self.assertEqual(tasks(view)[0]["issue_id"], one["issue_id"])
        self.assertEqual(tasks(view, 1), [])
        view = main.open_day("part-1")
        view = submit(tasks(view, 1)[0])
        self.assertEqual([d["progress"] for d in view["days"]], [20, 20])
        state = route("/api/study")()
        self.assertEqual((len(state["stats"]), len(state["history"])), (1, 2))
        self.assertEqual(len({h["family"] for h in state["history"]}), 2)
        self.assertEqual(state["summary"]["__course__"]["m"], 3.3)

    def test_A02(self):
        path = self.day / "lesson.md"
        initial = path.read_text("utf8")
        submit(tasks(self.course)[0])
        for bad in [
            "~~~ml\nid: [\n~~~",
            initial + initial,
            "~~~ml\nid: broken\nkind: link\ntarget: absent\n~~~",
        ]:
            path.write_text(bad, "utf8")
            self.bad_reload("lesson.md")
        path.write_text(initial, "utf8")
        meta = self.day / "chapter.yaml"
        meta.write_text(
            meta.read_text("utf8").replace("lesson.md", "../other.md"), "utf8"
        )
        self.bad_reload("chapter.yaml")

    def bad_reload(self, filename):
        with self.assertRaises(HTTPException) as failure:
            main.reload_course()
        self.assertEqual(failure.exception.status_code, 422)
        self.assertIn(filename, failure.exception.detail)
        self.assertEqual(main.course_data()["days"][0]["progress"], 20)

    def test_A05(self):
        items = tasks(self.course)
        self.assertEqual(len(items), 5)
        for n, t in enumerate(items, 1):
            self.assertEqual(submit(t)["days"][0]["progress"], n * 20)
        build(self.root, count=100)
        view = main.reload_course()
        self.assertEqual([t["id"] for t in items], [t["id"] for t in tasks(view)])
        block = view["days"][0]["sections"][0]["blocks"][0]
        self.assertEqual((view["days"][0]["progress"], block["remaining"]), (100, 95))

    def test_A14_A19(self):
        path = self.day / "lesson.md"
        path.write_text(
            path.read_text("utf8") + "\n<script>window.test_marker=1</script>\n", "utf8"
        )
        view = main.reload_course()
        self.assertNotIn(
            "<script>", view["days"][0]["sections"][0]["blocks"][-1]["html"]
        )
        view = submit(tasks(view)[0], False)
        state = route("/api/study")()
        h = state["history"][0]
        h.update(answer="PRIVATE-ANSWER", review="PRIVATE-REVIEW")
        state["notes"][h["item"]] = dict(
            memo="PRIVATE-NOTE",
            draft="PRIVATE-DRAFT",
            reason="PRIVATE-REASON token=secret123456  C:/Users/example/private",
        )
        with main.database() as c:
            c.execute(
                "INSERT INTO control_sessions(family,skill,profile_revision,snapshot,started_at,status) VALUES('private','skill',1,?,CURRENT_TIMESTAMP,'submitted')",
                (
                    json.dumps(
                        dict(
                            prompt="PRIVATE-CONTROL",
                            family="private",
                            id="z",
                            revision=1,
                        )
                    ),
                ),
            )
        for report in [
            study.markdown_report(state, view),
            route("/api/export/{kind}")("report")["text"],
        ]:
            for forbidden in ("PRIVATE-", "secret123456", "Users/example"):
                self.assertNotIn(forbidden, report)
            self.assertIn(h["prompt"], report)

    def start_written(self):
        task = dict(
            id="open",
            revision=1,
            prompt="Explain",
            type="written",
            family="new",
            difficulty=1,
            pool="control",
            skill="skill",
            explanation="PRIVATE-SOLUTION",
            rubric=[dict(id="criterion", points=100, full="first")],
            reference="Private",
        )
        bank = self.day / "bank" / "control.yaml"
        put(bank, [task])
        candidate = main.reload_course()
        submit(tasks(self.course)[0])
        with main.database() as c:
            c.execute(
                "UPDATE practice_clock SET completed_at=datetime('now','-73 hours')"
            )
        session = route("/api/exam/start")(exam.Plan(types=["written"]))
        self.assertNotIn("rubric", json.dumps(session))
        rid = session["id"]
        route("/api/exam/{rid}/draft")(
            rid, exam.Edit(index=0, answer="Example response")
        )
        return rid, task, bank

    def test_A21(self):
        rid, task, bank = self.start_written()
        task.update(revision=2, rubric_revision=2)
        task["rubric"][0]["full"] = "new"
        put(bank, [task])
        self.assertTrue(main.reload_course()["control_active"])
        route("/api/exam/{rid}/finish")(rid, "submit")
        with main.database() as c:
            data = main.cached(c)
            self.assertEqual(data["tasks"]["open"]["revision"], 2)
            aid = c.execute("SELECT id FROM attempts WHERE mode='control'").fetchone()[
                0
            ]
            old, answer, _ = assistant_api.frozen(c, data, aid, "open")
            self.assertEqual(
                (old["rubric"][0]["full"], answer), ("first", "Example response")
            )
            self.assertEqual(study.dashboard(c, data)["stats"][0]["m"], 1.7)
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM study_timeline").fetchone()[0], 2
            )

        route("/api/ai/settings")(assistant_api.Config(enabled=True))
        q = extras.Question(kind="grade", item="open", attempt=aid)
        meta = route("/api/ai/preview")(q)
        self.assertEqual(
            json.loads(meta["messages"][1]["content"])["criteria"][0]["full"], "first"
        )
        with patch.object(
            assistant_api, "send", return_value=(json.dumps(response(meta)), usage)
        ):
            route("/api/ai/send")(q)
        main.reload_course()
        grades = route("/api/study")()["stats"][0]
        self.assertEqual([grades["c"], grades["k"], grades["m"]], [90, 100, 46.7])
        self.assertEqual(main.control_overview()["recent"][0]["results"][0]["score"], 1)

    def test_exam_database_free_and_single_commit(self):
        rid, _, _ = self.start_written()
        with main.database() as c:
            entries = exam.load(c, rid)[3]
            entries[0]["task"]["type"] = "code"
            c.execute(
                "UPDATE exam_runs SET frozen=? WHERE id=?", (json.dumps(entries), rid)
            )
            deadline = control.utc_date(exam.load(c, rid)[2])
        finish = route("/api/exam/{rid}/finish")

        def fake(task, answer):
            with closing(sqlite3.connect(main.DB, timeout=0)) as other:
                other.execute("BEGIN IMMEDIATE")
                other.rollback()
            with patch.object(
                control, "utcnow", return_value=deadline + timedelta(seconds=5)
            ):
                self.assertIsNotNone(main.control_overview()["session"])
                with self.assertRaises(HTTPException):
                    finish(rid, "submit")
                with self.assertRaises(HTTPException):
                    route("/api/exam/{rid}/draft")(
                        rid, exam.Edit(index=0, answer="late")
                    )
            return dict(result="passed")

        with patch.object(exam, "check_source", side_effect=fake) as runner:
            result = finish(rid, "submit")
            self.assertEqual(result["results"][0]["score"], 1)
            self.assertEqual(runner.call_count, 1)
        with self.assertRaises(HTTPException):
            finish(rid, "submit")
        self.assertFalse(exam._grading)

    def test_second_launch(self):
        folder = main.DB.parent
        with single_instance(folder) as owner:
            owner.write(b"18234")
            second = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "from launch import single_instance;from pathlib import Path;import sys\nwith single_instance(Path(sys.argv[1])) as f: assert f is None",
                    str(folder),
                    "--no-browser",
                ],
                capture_output=True,
                timeout=15,
                check=True,
            )
            self.assertIn(b"18234", second.stdout)
        with single_instance(folder) as owner:
            self.assertIsNotNone(owner)

    def test_A22_one_exam_does_not_close_two_days(self):
        build(self.root, days=2)
        for day in range(2):
            path = self.root / f"day-{day}" / "lesson.md"
            with path.open("a", encoding="utf8") as file:
                file.write(
                    "~~~ml\n"
                    + yaml.safe_dump(
                        dict(
                            kind="slot",
                            skill="skill",
                            type="written",
                            id=f"control-{day}",
                            quota=1,
                            minutes=10,
                            pool="control",
                            difficulty=1,
                        )
                    )
                    + "~~~\n"
                )
        rid, _, _ = self.start_written()
        route("/api/exam/{rid}/finish")(rid, "submit")
        self.assertEqual([d["progress"] for d in main.course_data()["days"]], [60, 0])

    def test_A22_empty_control_not_done(self):
        with (self.day / "lesson.md").open("a", encoding="utf8") as file:
            file.write(
                "~~~ml\n"
                + yaml.safe_dump(
                    dict(
                        kind="slot",
                        skill="skill",
                        type="written",
                        id="control",
                        quota=1,
                        minutes=10,
                        pool="control",
                        difficulty=1,
                    )
                )
                + "~~~\n"
            )
        rid, _, _ = self.start_written()
        route("/api/exam/{rid}/draft")(rid, exam.Edit(index=0, answer=" "))
        route("/api/exam/{rid}/finish")(rid, "submit")
        self.assertEqual(main.course_data()["days"][0]["progress"], 10)
        with main.database() as c:
            self.assertEqual(
                c.execute(
                    "SELECT skipped,score FROM attempts WHERE mode='control'"
                ).fetchone(),
                (1, 0),
            )

    def test_A20(self):
        manifest = self.root / "course.yaml"
        data = yaml.safe_load(manifest.read_text("utf8"))
        data["skills"].append(
            dict(
                id="sql",
                title="SQL",
                revision=1,
                profile=dict(project=dict(weight=100, k=1, h=1)),
            )
        )
        put(manifest, data)
        folder = self.root / "day-1"
        put(
            folder / "chapter.yaml",
            dict(
                id="sql-day",
                title="SQL",
                revision=1,
                order=2,
                sections=[dict(id="sql-section", title="SQL", file="sql.md")],
            ),
        )

        def slot(i):
            return (
                "~~~ml\n"
                + yaml.safe_dump(
                    dict(
                        kind="slot",
                        skill="sql",
                        type="project",
                        id=f"sql-slot-{i}",
                        quota=1,
                        minutes=10,
                        pool="practice",
                        difficulty=1,
                    )
                )
                + "~~~\n"
            )

        (folder / "sql.md").write_text(slot(1), "utf8")
        with (self.day / "lesson.md").open("a", encoding="utf8") as file:
            file.write(slot(0))
        (folder / "starter").mkdir()
        (folder / "starter" / "query.sql").write_text("SELECT 1", "utf8")
        (folder / "db.sql").write_text("CREATE TABLE sample(x);", "utf8")
        put(
            folder / "check.yaml",
            dict(database="db.sql", ordered=False, expected_rows=[[1]]),
        )
        put(
            folder / "project.yaml",
            dict(
                schema=1,
                runtime="sqlite",
                starter="starter",
                entry="query.sql",
                checks=[
                    dict(
                        id="rows",
                        points=100,
                        kind="sql",
                        file="check.yaml",
                        public=True,
                    )
                ],
            ),
        )
        put(
            folder / "bank" / "tasks.yaml",
            [
                dict(
                    id=f"sql-{i}",
                    family=f"sql-{i}",
                    revision=1,
                    prompt=f"Query {i}",
                    type="project",
                    pool="practice",
                    skill="sql",
                    difficulty=1,
                    explanation="Check",
                    project_path="project.yaml",
                )
                for i in [0, 1]
            ],
        )
        change = main.reload_course()
        view = main.open_day("sql-section")
        self.assertEqual(len(view["days"][1]["sections"][0]["blocks"]), 1)
        for t in tasks(view):
            submit(t)
        for d in view["days"]:
            p = d["sections"][0]["blocks"][-1]["tasks"][0]
            result = main.check_code(
                p["id"],
                main.CodeSubmission(
                    revision=1,
                    answer=json.dumps({"query.sql": "SELECT 1"}),
                    rows=[[[1]]],
                ),
            )
        self.assertEqual([d["progress"] for d in result["course"]["days"]], [100, 100])
        summary = route("/api/study")()["summary"]
        self.assertEqual(summary["sql-day"]["m"], 100)
        self.assertEqual(summary["day-0"]["m"], 54.1)

    def test_quality_limits_do_not_reveal_questions(self):
        from app import quality

        data = main.snapshot()
        self.assertEqual(list(quality.bank_limits(data)), [("skill", 10, 0)])
        original = data["tasks"]["q-0"]
        controls = [
            dict(
                original,
                id=f"c{i}",
                pool="control",
                family=f"new{i}",
                prompt="SECRET",
                options=original["options"][:: 1 if i else -1],
            )
            for i in range(2)
        ]
        put(self.day / "bank" / "extra.yaml", controls)
        self.assertEqual(list(quality.bank_limits(main.snapshot())), [("skill", 10, 5)])
        report = quality.inspect_content(self.root, "", main.snapshot, False, {})
        row = next(x for x in report if x["label"].startswith("Возможности банка"))
        self.assertIn("C — 5%", row["detail"])
        self.assertEqual(row["status"], "warn")
        self.assertNotIn("SECRET", str(report))
        self.assertFalse(route("/api/study")()["history"])
