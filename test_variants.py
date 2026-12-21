"""Mechanics on disposable profiles. No Docker or external API calls."""

from pathlib import Path
import copy
from datetime import datetime, timedelta, timezone
import json
from tempfile import TemporaryDirectory
import shutil
from unittest import TestCase
from unittest.mock import patch
import yaml
from fastapi import HTTPException
from app import main, control, extras
from test_step4 import route


def find(course, variant):
    return next(
        t
        for day in course["days"]
        for sec in day["sections"]
        for b in sec["blocks"]
        for t in b.get("tasks", [])
        if t["id"] == variant
    )


def submit(t, answer):
    return main.submit(
        t["id"],
        main.Submission(revision=t["revision"], issue_id=t["issue_id"], answer=answer),
    )


class TestVariants(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.course = home / "courses" / "ML-Engineer"
        shutil.copytree(Path(__file__).parent / "fixtures" / "ML-Engineer", self.course)
        overrides = patch.multiple(
            main, COURSE=self.course, DB=home / "userdata" / "progress.sqlite"
        )
        overrides.start()
        self.addCleanup(overrides.stop)
        self.initial = main.open_day()
        self.a = find(self.initial, "default-choice")

    def test_issue_repeat_and_shuffle(self):
        a = self.a
        self.assertNotIn("default-choice-b", json.dumps(self.initial))
        with self.assertRaises(HTTPException):
            main.submit("default-choice-b", main.Submission(revision=1, answer=["one"]))
        with self.assertRaises(HTTPException):
            route("/api/reveal/{item}/{level}")("default-choice-b", 0)
        main.change_variant(a["id"], a["issue_id"], "shown")
        with main.database() as db:
            self.assertTrue(
                db.execute(
                    "SELECT shown_at FROM practice_issues WHERE id=?", (a["issue_id"],)
                ).fetchone()[0]
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], 0
            )
        clone = copy.deepcopy(main.snapshot()["tasks"][a["id"]])
        clone.update(id="a-before-everyone")
        clone["options"].reverse()
        clone["options"][0]["id"] = "new-option-id"
        (self.course / "day-01" / "bank" / "duplicate.yaml").write_text(
            yaml.safe_dump([clone]), encoding="utf-8"
        )
        self.assertEqual(find(main.reload_course(), a["id"])["issue_id"], a["issue_id"])
        failed = submit(a, ["call"])
        shown = find(failed, a["id"])
        self.assertEqual(shown["variants_left"], 1)
        self.assertIn("[1, 2]", shown["mistake"]["example"])
        self.assertIn("def", shown["mistake"]["reason"])
        self.assertEqual(failed["days"][0]["progress"], 1.4)
        b_id = main.change_variant(a["id"], a["issue_id"], "next")["variant"]
        self.assertEqual(b_id, "default-choice-b")
        course = main.course_data()
        self.assertEqual(course["days"][0]["progress"], 1.4)
        b = find(course, b_id)
        self.assertEqual(b["family"], a["family"])
        self.assertNotIn('"id": "default-choice"', json.dumps(course))
        with self.assertRaises(HTTPException):
            submit(a, ["def"])
        failed_b = find(submit(b, ["three"]), b_id)
        self.assertEqual(failed_b["variants_left"], 0)
        with self.assertRaises(HTTPException) as e:
            main.change_variant(b_id, b["issue_id"], "next")
        self.assertIn("Новых вариантов", e.exception.detail)
        self.assertEqual(find(main.course_data(), b_id)["issue_id"], b["issue_id"])
        next_course = main.change_variant(b_id, b["issue_id"], "repeat")["course"]
        again = find(next_course, b_id)
        self.assertNotEqual(again["issue_id"], b["issue_id"])
        self.assertNotIn("mistake", again)
        self.assertNotIn("answer", again["state"])
        submit(again, ["two"])
        with main.database() as db:
            attempts = db.execute(
                "SELECT item,issue_id FROM attempts ORDER BY id"
            ).fetchall()
            self.assertEqual(
                attempts, [(t["id"] + "@1", t["issue_id"]) for t in (a, b, again)]
            )
        stats = next(s for s in route("/api/study")()["stats"] if s["id"] == "defaults")
        self.assertEqual(stats["m"], 0)
        self.assertEqual(
            next(d for d in stats["details"] if d["kind"] == "single")["n"], 1
        )

    def test_control_boundary_and_assistance(self):
        base = datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc)
        with patch.object(control, "utcnow", return_value=base):
            submit(self.a, ["call"])
        with main.database() as db:
            data = main.cached(db)
            task = data["tasks"]["default-choice"]
            for id_, fam, prompt in [
                ("a-known", task["family"], "Знакомое семейство"),
                ("b-shuffle", "shuffle", task["prompt"]),
                ("c-fresh", "fresh", "Контрольный вопрос"),
            ]:
                data["tasks"][id_] = dict(
                    task,
                    id=id_,
                    family=fam,
                    pool="control",
                    prompt=prompt,
                    options=list(reversed(task["options"])),
                    hints=["закрыто"],
                )
            main.save(db, data)
        next_t = main.change_variant(self.a["id"], self.a["issue_id"], "next")["course"]
        b = find(next_t, "default-choice-b")
        with patch.object(control, "utcnow", return_value=base + timedelta(hours=1)):
            submit(b, ["two"])
        with patch.object(
            control, "utcnow", return_value=base + timedelta(hours=73, seconds=-1)
        ):
            from app import exam
            self.assertEqual(main.control_overview()["available"], 0)
            with self.assertRaises(HTTPException):
                route("/api/exam/start")(exam.Plan())
        with patch.object(control, "utcnow", return_value=base + timedelta(hours=73)):
            self.assertEqual(main.control_overview()["available"], 1)
            session = route("/api/exam/start")(exam.Plan())
            self.assertEqual(session["questions"][0]["prompt"], "Контрольный вопрос")
            self.assertFalse(
                {"hints", "correct", "family", "skill", "explanation"}.intersection(
                    session
                )
            )
            with self.assertRaises(HTTPException):
                route("/api/reveal/{item}/{level}")(b["id"], 0)
            with self.assertRaises(HTTPException):
                route("/api/ai/preview")(
                    extras.Question(kind="reference", question="help")
                )
            with self.assertRaises(HTTPException):
                submit(b, ["one"])
            route("/api/exam/{rid}/draft")(session["id"], exam.Edit(index=0,answer=["def"]))
            route("/api/exam/{rid}/finish")(session["id"], "submit")
        with main.database() as db:
            self.assertEqual(
                db.execute(
                    "SELECT family,mode,hints_used FROM attempts ORDER BY id DESC LIMIT 1"
                ).fetchone(),
                ("fresh", "control", 0),
            )

    def test_draft_after_grade_and_offline(self):
        item = "default-fix"
        t = find(self.initial, item)
        with patch(
            "app.docker_runtime.run_isolated",
            return_value={"result": "passed", "cases": []},
        ):
            main.check_code(
                item,
                main.CodeSubmission(
                    revision=1, issue_id=t["issue_id"], answer="graded"
                ),
            )
        route("/api/note/{item}")(item + "@1", extras.Note(draft="unfinished"))
        req = extras.Question(kind="help", item=item, question="почему?")
        with self.assertRaises(HTTPException) as e:
            route("/api/ai/send")(req)
        self.assertEqual(e.exception.status_code, 503)
        self.assertEqual(find(main.course_data(), item)["state"]["score"], 1)
        stats = route("/api/study")()
        self.assertEqual(stats["notes"][item + "@1"]["draft"], "unfinished")
        self.assertEqual([x["answer"] for x in stats["history"]], ["graded"])
        with main.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ai_calls").fetchone()[0], 0)


if __name__ == "__main__":
    import unittest

    unittest.main()
