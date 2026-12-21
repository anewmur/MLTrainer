"""Regression cases for plans, independent reassessment, and repeated practice."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from fastapi import HTTPException
from app import (
    main,
    control,
    exam,
    criteria,
    extras,
    study,
    assistant_api as ai,
    projects,
    llm,
)
from test_step4 import route
from test_step7 import response, usage
from test_step8 import build, tasks, put, submit


class Step9(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.root = home / "course"
        build(self.root, days=2, count=12)
        env = patch.multiple(
            main, COURSE=self.root, DB=home / "userdata" / "progress.sqlite"
        )
        env.start()
        self.addCleanup(env.stop)
        self.initial = main.course_data()

    def rows(self, sql):
        with closing(sqlite3.connect(main.DB)) as c:
            return c.execute(sql).fetchall()

    def state(self):
        return route("/api/study")()

    def test_reads_do_not_reserve_and_second_day_can_start_first(self):
        self.assertFalse(any(d["started"] for d in self.initial["days"]))
        for _ in range(2):
            main.course_data()
            route("/api/export/{kind}")("report")
            main.control_overview()
            main.reload_course()
        self.assertFalse(self.rows("SELECT * FROM practice_issues"))
        later = main.open_day("part-1")
        self.assertFalse(tasks(later))
        ids = [t["issue_id"] for t in tasks(later, 1)]
        submit(tasks(later, 1)[0])
        main.open_day("part-1")
        route("/api/export/{kind}")("report")
        self.assertEqual(len(self.rows("SELECT * FROM practice_issues")), 5)
        both = main.open_day("part-0")
        self.assertEqual(ids, [t["issue_id"] for t in tasks(both, 1)])
        self.assertEqual(
            len(self.rows("SELECT DISTINCT family FROM practice_issues")), 10
        )
        self.assertEqual([d["progress"] for d in both["days"]], [0, 20])

    def test_reload_plan(self):
        submit(tasks(main.open_day())[0])
        lesson = self.root / "day-0" / "lesson.md"
        old = lesson.read_text("utf8")
        lesson.write_text(old.replace("quota: 5", "quota: 4"), "utf8")
        change = main.reload_course()
        self.assertEqual(change["days"][0]["progress"],25)
        lesson.write_text(old.replace("quota: 5", "quota: 2"), "utf8")
        result=main.reload_course()
        self.assertEqual(result["days"][0]["progress"], 50)
        self.assertFalse(tasks(result, 1))

    def test_explicit_repeat(self):
        item = tasks(main.open_day())[0]
        cmd = main.Submission(
            answer=["a"],
            issue_id=item["issue_id"],
            revision=1,
        )
        when = datetime(2026, 1, 1, tzinfo=timezone.utc)
        with patch.object(control, "utcnow", return_value=when):
            main.submit(item["id"], cmd)
        with patch.object(control, "utcnow", return_value=when + timedelta(hours=72)):
            cmd.seconds = 100
            main.submit(item["id"], cmd)
            self.assertEqual(len(self.state()["history"]), 2)
            self.assertEqual(self.state()["stats"][0]["details"][0]["n"], 1)
            self.assertEqual(
                self.rows("SELECT completed_at FROM practice_clock"),
                [((when + timedelta(hours=72)).isoformat(),)],
            )

    def test_parallel_submissions(self):
        task = tasks(main.open_day())[0]
        cmd = main.Submission(answer=["b"], revision=1)
        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(lambda _: main.submit(task["id"], cmd), range(4)))
        self.assertEqual([d["days"][0]["progress"] for d in result], [20] * 4)
        self.assertEqual(len(self.rows("SELECT id FROM attempts")), 4)

    def test_code_repeat(self):
        with (
            patch.object(
                main, "COURSE", Path(__file__).parent / "fixtures" / "ML-Engineer"
            ),
            patch.object(main, "DB", self.root / "sandbox.db"),
        ):
            main.open_day()
            cmd = main.CodeSubmission(
                revision=1, answer="unexecuted"
            )

            def run(*args):
                return dict(result="failed", cases=[])

            with patch("app.docker_runtime.run_isolated", side_effect=run) as runner:
                first = main.check_code("default-fix", cmd)
                replay = main.check_code("default-fix", cmd)
                self.assertEqual(first["verdict"], replay["verdict"])
                self.assertEqual(len(self.state()["history"]), 2)

    def test_failure_rolls_back(self):
        item = tasks(main.open_day())[0]
        cmd = main.Submission(revision=1, answer=["a"])
        with patch.object(
            study, "checkpoint", side_effect=RuntimeError("test rollback")
        ):
            with self.assertRaises(RuntimeError):
                main.submit(item["id"], cmd)
        for table in ("attempts", "practice_clock"):
            self.assertFalse(self.rows("SELECT * FROM " + table))
        main.submit(item["id"], cmd)
        self.assertEqual(len(self.state()["history"]), 1)

    def test_critical_gate_requires_matching_clean_control(self):
        t = datetime.now(timezone.utc)

        def row(family, passed, criterion="project:leak", **kwargs):
            return dict(
                dict(
                    type="project",
                    mode="control",
                    options=0,
                    family=family,
                    factor=1,
                    clean=True,
                    at=t.isoformat(),
                    score=int(passed),
                    pending=False,
                    critical=not passed,
                    critical_checks={criterion: passed},
                ),
                **kwargs,
            )

        rows = [
            row("practice", False, mode="practice"),
            row("other", True, "project:other"),
        ]

        def check():
            return study.summarize(rows, {"project": dict(weight=100, k=1, h=1)}, t)

        self.assertIn("критическая", check()["status"])
        for x in [
            row("newpractice", True, mode="practice"),
            row("practice", True),
            row("disputed", True, pending=True),
            row("aided", True, clean=False),
            row("skip", True, skipped=True),
        ]:
            self.assertTrue(criteria.outstanding(rows + [x]))
        rows.append(row("retest", True))
        self.assertEqual(check()["status"], "Устойчивый")
        self.assertEqual(check()["unresolved_critical"], 0)
        rows.append(row("later", False))
        self.assertEqual(check()["unresolved_critical"], 1)

    def test_project_verdict_matching(self):
        checks = [dict(id=k, critical=True, points=50) for k in ("window", "train")]
        t = dict(type="project", project=dict(checks=checks))
        result = projects.verdict(checks, dict(window=1, train=0))
        self.assertEqual(
            criteria.project(t, result),
            {"project:window": True, "project:train": False},
        )
        self.assertEqual(result["score"], 0.49)
        self.assertNotIn("window", str(result["cases"]))

    def test_written_recheck_and_persistent_control_credits(self):
        for day in [0, 1]:
            with (self.root / f"day-{day}" / "lesson.md").open(
                "a", encoding="utf8"
            ) as file:
                file.write(
                    f"~~~ml\nkind: slot\nid: exam-{day}\nskill: skill\ntype: written\nminutes: 10\ndifficulty: 1\nquota: 1\npool: control\n~~~\n"
                )
        base = dict(
            type="written",
            pool="control",
            difficulty=1,
            revision=1,
            skill="skill",
            explanation="Feedback",
        )
        bank = [
            dict(
                base,
                id=f"w{i}",
                family=f"wf{i}",
                prompt=f"Question {i}",
                rubric=[
                    dict(
                        id="r",
                        full="full",
                        points=100,
                        criterion_id="leak",
                        critical=True,
                    )
                ],
            )
            for i in [0, 1]
        ]
        put(self.root / "day-0" / "bank" / "written.yaml", bank)
        main.reload_course()
        submit(tasks(main.open_day("part-1"), 1)[0])
        main.open_day("part-0")
        with main.database() as c:
            c.execute(
                "UPDATE practice_clock SET completed_at=datetime('now','-73 hours')"
            )
        route("/api/ai/settings")(ai.Config(enabled=True))
        for fraction in (0, 1):
            rid = route("/api/exam/start")(exam.Plan(types=["written"]))["id"]
            route("/api/exam/{rid}/draft")(
                rid, exam.Edit(index=0, answer="My answer")
            )
            route("/api/exam/{rid}/finish")(rid, "submit")
            aid, item = self.rows(
                "SELECT id,item FROM attempts WHERE mode='control' ORDER BY id DESC"
            )[0]
            cmd = extras.Question(kind="grade", attempt=aid, item=item.split("@")[0])
            with (
                patch.object(llm, "vault", None),
                patch.object(llm, "request", None),
            ):
                meta = route("/api/ai/preview")(cmd)
                with patch.object(
                    ai,
                    "send",
                    return_value=(json.dumps(response(meta, fraction)), usage),
                ):
                    route("/api/ai/send")(cmd)
            self.assertEqual(
                self.state()["stats"][0]["unresolved_critical"], 1 - fraction
            )
            if fraction == 0:
                self.assertEqual(
                    [d["progress"] for d in main.course_data()["days"]], [0, 60]
                )
                self.assertEqual(
                    self.rows("SELECT slot FROM check_credits"), [("exam-1",)]
                )
        self.assertEqual(
            self.rows("SELECT slot FROM check_credits ORDER BY session"),
            [("exam-1",), ("exam-0",)],
        )
        self.assertEqual(
            self.rows("SELECT critical FROM attempts WHERE mode='control' ORDER BY id"),
            [(1,), (0,)],
        )
        route("/api/dispute/{attempt}")(aid, extras.Note(reason="recheck"))
        self.assertEqual(self.state()["stats"][0]["unresolved_critical"], 1)

    def test_project_critical_saved_and_resolved_from_independent_family(self):
        manifest = self.root / "course.yaml"
        put(
            manifest,
            dict(
                schema=1,
                id="audit",
                title="Audit",
                skills=[
                    dict(
                        id="skill",
                        revision=2,
                        title="Test",
                        profile=dict(project=dict(weight=100, k=1, h=1)),
                    )
                ],
            ),
        )
        day = self.root / "day-0"
        with (day / "lesson.md").open("a", encoding="utf8") as f:
            f.write(
                "~~~ml\nkind: slot\nid: project-plan\nminutes: 5\nquota: 1\nskill: skill\ntype: project\npool: practice\ndifficulty: 1\n~~~\n"
            )
        (day / "starter").mkdir()
        (day / "starter" / "main.py").write_text("# inert", encoding="utf8")
        put(day / "tests.yaml", dict(function="f", cases=[dict(args=[1], expected=2)]))
        checks = [
            dict(id="time", points=75, kind="io", file="tests.yaml", critical=True),
            dict(id="order", points=25, kind="io", file="tests.yaml", critical=True),
        ]
        put(
            day / "project.yaml",
            dict(
                schema=1,
                runtime="python",
                entry="main.py",
                starter="starter",
                checks=checks,
            ),
        )
        put(
            day / "bank" / "project.yaml",
            [
                dict(
                    id="task-" + pool,
                    family="family-" + pool,
                    skill="skill",
                    revision=1,
                    prompt="different " + pool,
                    pool=pool,
                    difficulty=1,
                    type="project",
                    project_path="project.yaml",
                    explanation="test",
                )
                for pool in ["practice", "control"]
            ],
        )
        main.reload_course()
        main.open_day()
        source = json.dumps({"main.py": "# inert"})
        cmd = main.CodeSubmission(
            answer=source, revision=1
        )
        with patch.object(
            projects,
            "run",
            return_value=projects.verdict(checks, dict(time=0, order=1)),
        ):
            main.check_code("task-practice", cmd)
        self.assertEqual(self.state()["stats"][0]["unresolved_critical"], 1)
        with main.database() as c:
            c.execute(
                "UPDATE practice_clock SET completed_at=datetime('now','-73 hours')"
            )
        with patch.object(exam, "usable", return_value=True):
            rid = route("/api/exam/start")(exam.Plan(types=["project"]))["id"]
        route("/api/exam/{rid}/draft")(
            rid, exam.Edit(index=0, answer=source)
        )
        with patch.object(
            projects,
            "run",
            return_value=projects.verdict(checks, dict(time=1, order=1)),
        ):
            route("/api/exam/{rid}/finish")(rid, "submit")
        first, last = self.rows("SELECT critical_checks FROM attempts ORDER BY id")
        self.assertEqual(
            json.loads(first[0]), {"project:time": False, "project:order": True}
        )
        self.assertEqual(
            json.loads(last[0]), {"project:time": True, "project:order": True}
        )
        self.assertEqual(self.state()["stats"][0]["status"], "Устойчивый")
        self.assertNotIn("project:time", json.dumps(self.state()))

    def test_legacy_retest_all_possible_criteria(self):
        t = dict(
            type="project",
            project=dict(
                checks=[dict(id="a", critical=True), dict(id="b", critical=True)]
            ),
        )
        r = dict(
            family="old", critical=True, pending=False, skipped=False, mode="practice"
        )
        r["critical_checks"] = criteria.recover(t, r, None)
        self.assertEqual(r["critical_checks"], {"project:a": None, "project:b": None})

        def passed(code):
            return dict(
                family=code,
                critical=False,
                mode="control",
                clean=True,
                factor=1,
                pending=False,
                critical_checks={"project:" + code: True},
            )

        self.assertEqual(criteria.outstanding([r, passed("a")]), {"project:b"})
        self.assertFalse(criteria.outstanding([r, passed("a"), passed("b")]))

    def test_shared_id_and_duplicate_guard(self):
        rule = dict(id="time", criterion_id="same", critical=True)
        self.assertEqual(criteria.key("written", rule), criteria.key("project", rule))
        with self.assertRaises(ValueError):
            criteria.validate("review", [rule, dict(rule, id="second")])
        self.assertNotEqual(
            criteria.key("written", dict(id="x")), criteria.key("project", dict(id="x"))
        )

    def test_no_repurpose_of_open_slot(self):
        main.open_day()
        lesson = self.root / "day-0" / "lesson.md"
        lesson.write_text(
            lesson.read_text("utf8").replace("difficulty: 1", "difficulty: 2"), "utf8"
        )
        self.assertEqual(main.reload_course()["days"][0]["sections"][0]["blocks"][0]["difficulty"],2)
