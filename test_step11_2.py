import copy
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from app import main, study, review, variants, control
from test_step4 import route


class RoadmapStep112Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.object(main, "DB", Path(tmp.name) / "progress.sqlite")
        env.start()
        self.addCleanup(env.stop)
        main._course_cache.clear()
        self.addCleanup(main._course_cache.clear)
        main.open_day()

    def _task_for_day_skill(self, data, day_id, skill):
        day = next(d for d in data["days"] if d["id"] == day_id)
        for section in day["sections"]:
            for block in section["blocks"]:
                if block.get("kind") == "task":
                    task = data["tasks"].get(block.get("id"))
                    if task and task["skill"] == skill:
                        return task
                elif block.get("kind") == "slot" and block.get("fixed"):
                    task = data["tasks"].get(block.get("fixed"))
                    if task and task["skill"] == skill:
                        return task
        raise AssertionError(f"Нет задачи {day_id} / {skill}")

    def test_soon_unknown_skills_do_not_break_and_weight_counts(self):
        data = main.snapshot()
        self.assertEqual(len(data["domains"]), 10)
        self.assertEqual(len(data["roadmap"]), 14)
        self.assertIn("linear_models", data["roadmap"][2]["skills"])
        self.assertNotIn("linear_models", data["skills"])

        with main.database() as conn:
            state = study.dashboard(conn, data)
            bar = next(
                b
                for b in state["competency_bars"]
                if b["domain"] == "Data Engineering"
            )
            self.assertEqual(sum(seg["weight"] for seg in bar["segments"]), 100)
            self.assertTrue(any(seg["status"] == "soon" for seg in bar["segments"]))

    def test_invalid_domain_contribution_sum_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            course_dir = Path(tmp)
            shutil.copyfile(main.COURSE / "day-01.md", course_dir / "day-01.md")
            raw = yaml.safe_load((main.COURSE / "course.yaml").read_text(encoding="utf8"))
            raw["roadmap"][0]["contributions"]["Python"] = 90
            (course_dir / "course.yaml").write_text(
                yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), encoding="utf8"
            )
            with patch.object(main, "COURSE", course_dir):
                with self.assertRaisesRegex(ValueError, "должна быть 100"):
                    main.snapshot()

    def test_attempt_in_python01_does_not_earn_in_other_day_same_skill(self):
        with main.database() as conn:
            data = main.cached(conn)
            task = self._task_for_day_skill(data, "python-01", "py_internals")
            variants.require(conn, task)
            study.record(conn, data, task, "answer", 1)

            data2 = copy.deepcopy(data)
            by_chapter = {x["chapter_id"]: x for x in data2["roadmap"]}
            by_chapter["python-01"]["contributions"]["Python"] = 50
            data2["roadmap"].append(
                {
                    "chapter_id": "fake-soon",
                    "order": 99,
                    "title": "Fake soon",
                    "planned_minutes": 1,
                    "topics": [],
                    "skills": ["py_internals"],
                    "contributions": {"Python": 50},
                }
            )
            state = study.dashboard(conn, data2)
            bar = next(
                b for b in state["competency_bars"] if b["domain"] == "Python"
            )
            seg = next(
                s for s in bar["segments"] if s["chapter_id"] == "fake-soon"
            )
            self.assertEqual(seg["status"], "soon")
            self.assertEqual(seg["passed_pct"], 0)
            self.assertEqual(seg["earned_pct"], 0)

    def test_p_d_d_separate_by_domain_inside_day(self):
        with main.database() as conn:
            data = main.cached(conn)
            task = self._task_for_day_skill(data, "python-01", "py_internals")
            variants.require(conn, task)
            study.record(conn, data, task, "answer", 1)

            state = study.dashboard(conn, data)
            de_bar = next(
                b
                for b in state["competency_bars"]
                if b["domain"] == "Data Engineering"
            )
            de_seg = next(
                s for s in de_bar["segments"] if s["chapter_id"] == "python-01"
            )
            self.assertEqual(de_seg["p_pct"], 0)
            self.assertEqual(de_seg["m_pct"], 0)

            py_bar = next(
                b for b in state["competency_bars"] if b["domain"] == "Python"
            )
            py_seg = next(
                s for s in py_bar["segments"] if s["chapter_id"] == "python-01"
            )
            self.assertGreater(py_seg["p_pct"], 0)

    def test_review_intervals_and_completion_threshold(self):
        self.assertEqual(review.INTERVALS, (1, 3, 7, 14, 30))
        now = control.utcnow()

        def row(aid, family):
            return {
                "aid": aid,
                "item": f"item_{aid}",
                "family": family,
                "skill": "s",
                "score": 1,
                "pending": False,
                "factor": 1.0,
                "at": now.isoformat(),
            }

        rows4 = [row(1, "f0")] + [row(i + 2, f"f{i + 1}") for i in range(4)]
        reminder = review.schedule({}, "s", "Skill", rows4, [], {}, now)
        self.assertIsNotNone(reminder)
        self.assertEqual(reminder["stage"], 5)

        rows5 = rows4 + [row(6, "f5")]
        self.assertIsNone(review.schedule({}, "s", "Skill", rows5, [], {}, now))

    def test_domain_totals_match_competency_tree_and_api_study(self):
        with main.database() as conn:
            data = main.cached(conn)
            task = self._task_for_day_skill(data, "python-01", "py_internals")
            variants.require(conn, task)
            study.record(conn, data, task, "answer", 1)

        state = route("/api/study")()
        self.assertEqual(len(state["roadmap"]), 14)
        self.assertEqual(len(state["competency_bars"]), 10)
        for bar in state["competency_bars"]:
            dom = state["domains"][bar["domain"]]
            self.assertAlmostEqual(dom["m"], bar["earned_total"], places=1)
            self.assertAlmostEqual(dom["d"], bar["passed_total"], places=1)
            self.assertAlmostEqual(dom["c"], bar["c"], places=1)
            self.assertEqual(dom.get("k"), bar["k"])


if __name__ == "__main__":
    unittest.main()
