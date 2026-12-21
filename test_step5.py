from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException
import json
import shutil
import yaml
from app import main, exam, control, study, review
from test_step4 import route


def fixture(home):
    course = home / "courses" / "ML-Engineer"
    shutil.copytree(Path(__file__).parent / "fixtures" / "ML-Engineer", course)
    root = course / "test-extra"
    (root / "bank").mkdir(parents=True)
    (root / "chapter.yaml").write_text(
        yaml.safe_dump(
            dict(
                id="test-day",
                order=8,
                revision=1,
                title="Тест переходов",
                sections=[
                    dict(id=f"layer{i}", title=f"Уровень {i}", file=f"s{i}.md")
                    for i in range(4)
                ],
            ),
            allow_unicode=True,
        ),
        "utf8",
    )
    for i in range(4):
        blocks = [dict(kind="text", id=f"p{i}", body="Пояснение " + str(i))]
        if not i:
            blocks.extend(
                [
                    dict(kind="code", id="left", body="a = 1"),
                    dict(kind="code", id="right", body="a = 2"),
                    dict(kind="compare", id="both", left="left", right="right"),
                    dict(
                        kind="variants",
                        id="swap",
                        items=["left", "right"],
                        labels=["Один", "Два"],
                    ),
                    dict(
                        kind="sequence",
                        id="frames",
                        frames=[
                            dict(
                                body=str(n),
                                question="Что дальше?" if n == 4 else "",
                                code_id="left",
                                lines=[1],
                            )
                            for n in range(1, 6)
                        ],
                    ),
                ]
            )
        if i < 3:
            blocks.append(
                dict(
                    kind="link",
                    id=f"ref{i}",
                    target=f"p{i + 1}",
                    label=f"Подробнее {i}",
                )
            )
        (root / f"s{i}.md").write_text(
            "\n".join(
                "~~~ml\n" + yaml.safe_dump(b, allow_unicode=True) + "~~~"
                for b in blocks
            ),
            "utf8",
        )
    bank = [
        dict(
            kind="task",
            id="question-" + str(i),
            revision=1,
            family="fresh-" + str(i),
            type="predict",
            difficulty=1,
            skill="identity",
            pool=mode,
            prompt="Вопрос " + str(i),
            expected=str(i),
            explanation="Проверено " + str(i),
        )
        for i, mode in enumerate(
            ["control", "control", "learn", "practice", "practice"]
        )
    ]
    (root / "bank" / "items.yaml").write_text(
        yaml.safe_dump(bank, allow_unicode=True), "utf8"
    )
    return course


class Suite(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        env = patch.multiple(
            main, COURSE=fixture(home), DB=home / "userdata" / "progress.sqlite"
        )
        env.start()
        self.addCleanup(env.stop)
        course = main.open_day()
        issued = next(
            t
            for b in course["days"][0]["sections"][1]["blocks"]
            for t in b.get("tasks", [])
        )
        main.submit(issued["id"], main.Submission(answer="1", revision=1))
        with main.database() as c:
            c.execute(
                "UPDATE practice_clock SET completed_at=datetime('now','-73 hours')"
            )

    def test_batch(self):
        start = route("/api/exam/start")
        with self.assertRaises(HTTPException):
            start(exam.Plan(count=4))
        self.assertEqual(main.control_overview()["available"], 3)
        b = start(exam.Plan(count=2))
        self.assertEqual(len(b["questions"]), 2)
        self.assertNotIn("expected", json.dumps(b))
        rid = b["id"]
        save = route("/api/exam/{rid}/draft")
        edit = exam.Edit(index=0, answer="x", flag=True, cursor=1)
        save(rid, edit)
        self.assertTrue(save(rid,edit)["saved"])
        restored = main.control_overview()["session"]
        self.assertEqual(restored["cursor"], 1)
        self.assertTrue(restored["questions"][0]["flag"])
        self.assertEqual(b["deadline"], restored["deadline"])
        with self.assertRaises(HTTPException):
            main.course_data()
        finish = route("/api/exam/{rid}/finish")
        response = finish(rid, "submit")
        self.assertTrue(response["results"][1]["skipped"])
        with self.assertRaises(HTTPException):
            finish(rid, "submit")
        self.assertEqual(main.control_overview()["available"], 1)
        with main.database() as c:
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM attempts WHERE mode='control'"
                ).fetchone()[0],
                2,
            )

    def test_timeout(self):
        start = route("/api/exam/start")
        b = start(exam.Plan(count=2, minutes=1))
        route("/api/exam/{rid}/draft")(
            b["id"], exam.Edit(index=1, answer="saved")
        )
        later = control.utc_date(b["deadline"]) + timedelta(seconds=1)
        with patch.object(control, "utcnow", return_value=later):
            self.assertIsNotNone(main.control_overview()["session"])
            with main.database(): pass
            info = main.control_overview()
            self.assertIsNone(info["session"])
            self.assertEqual(info["recent"][0]["status"], "expired")
            self.assertTrue(info["recent"][0]["results"][0]["skipped"])
            self.assertEqual(info["recent"][0]["results"][1]["answer"], "saved")

    def test_learn_and_leave(self):
        for mode, action in (("learn", "submit"), ("control", "leave")):
            b = route("/api/exam/start")(exam.Plan(mode=mode))
            route("/api/exam/{rid}/draft")(
                b["id"], exam.Edit(index=0, answer="2")
            )
            route("/api/exam/{rid}/finish")(b["id"], action)
        with main.database() as c:
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], 1
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM exam_runs WHERE status!='open'"
                ).fetchone()[0],
                2,
            )

    def test_review(self):
        pick = route("/api/practice/{sid}")
        before = main.course_data()["days"][0]["progress"]
        result = pick("identity", kind="predict")
        self.assertEqual(pick("identity", kind="predict")["item"], result["item"])
        self.assertIn(result["item"], json.dumps(result["course"]))
        main.submit(result["item"], main.Submission(revision=1, answer="0"))
        self.assertNotEqual(pick("identity", kind="predict")["item"], result["item"])
        self.assertEqual(main.course_data()["days"][0]["progress"], before)
        route("/api/schedule/{sid}")("identity", review.Preference(disabled=True))
        state = route("/api/study")()
        self.assertTrue(state["due"][0]["disabled"])
        self.assertEqual(len(state["timeline"]), 2)

    def test_spec_math(self):
        now = datetime.now(timezone.utc)
        profile = {
            k: dict(weight=w, k=n, h=h)
            for k, w, n, h in [
                ("single", 5, 6, 2),
                ("multi", 10, 4, 2),
                ("predict", 10, 3, 1),
                ("written", 15, 3, 1),
                ("review", 15, 2, 1),
                ("code", 20, 2, 1),
                ("project", 25, 1, 1),
            ]
        }

        def row(kind, i, score=1, a=1):
            return dict(
                type=kind,
                family=f"{kind}{i}",
                mode="practice",
                factor=a,
                score=score,
                options=4,
                pending=False,
            )

        def calc(items):
            return study.summarize(items, profile, now)

        choices = [
            row(k, i) for k in ("single", "multi") for i in range(profile[k]["k"])
        ]
        self.assertEqual([calc(choices)[k] for k in ("m", "d", "c")], [15, 15, 0])
        for n, value in [(1, 0), (3, 2.2)]:
            self.assertEqual(
                calc([row("single", i, int(i < n)) for i in range(4)])["m"], value
            )
        self.assertEqual(calc([row("code", 0), row("code", 1, 0.8, 0.5)])["m"], 14)
        rows = [
            row(kind, i, 1, s)
            for kind, s in zip(profile, [0.9, 0.8, 0.75, 0.6, 0.8, 0.55, 0.4])
            for i in range(profile[kind]["k"])
        ]
        self.assertEqual(calc(rows)["m"], 62)
        self.assertEqual(
            calc([dict(row("single", 1, 0), skipped=True), row("single", 2)])["m"], 0.8
        )
        self.assertIsNone(calc([])["k"])
