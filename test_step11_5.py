"""Step 11.5 contracts: adaptive Livecoding assign + progress.js cleanup."""

import sqlite3
import unittest
from pathlib import Path

from app import livecoding as lc, check_worker, docker_runtime


ROOT = Path(__file__).resolve().parent


class Step115Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = lc.load_bank(ROOT / "livecoding" / "bank.yaml")

    def test_bank_48_plus_and_all_solutions_pass_local(self):
        bank = self.bank
        self.assertGreaterEqual(len(bank), 48)
        categories = {p["category"] for p in bank.values()}
        self.assertGreaterEqual(len(categories), 10)
        self.assertIn("sorted-squares", bank)
        for pid, p in bank.items():
            with self.subTest(pid=pid):
                self.assertTrue(p["prompt"].strip())
                self.assertTrue(p["time_complexity"].strip())
                self.assertTrue(p["space_complexity"].strip())
                cases = check_worker.check(
                    {"source": p["solution"], "check": p["check"]}
                )
                self.assertTrue(
                    cases and all(c["passed"] for c in cases), cases
                )

        # A few sample tasks through the local isolated runtime.
        for pid, p in list(bank.items())[:3]:
            with self.subTest(pid=pid):
                verdict = docker_runtime.run_isolated(
                    p["solution"], p["check"], local=True
                )
                self.assertEqual(verdict["result"], "passed")
                verdict = docker_runtime.run_isolated(
                    p["starter"], p["check"], local=True
                )
                self.assertEqual(verdict["result"], "failed")

    def test_adaptive_assign_prioritizes_weak_categories(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE preferences(name TEXT PRIMARY KEY, value TEXT)")
        lc.migrate(db)

        # Pick a category with at least two tasks to seed weakness signals.
        weak_cat = None
        for cat in sorted({p["category"] for p in self.bank.values()}):
            tasks = [pid for pid, p in self.bank.items() if p["category"] == cat]
            if len(tasks) >= 2:
                weak_cat = cat
                break
        self.assertIsNotNone(weak_cat)
        weak_tasks = [
            pid for pid, p in self.bank.items() if p["category"] == weak_cat
        ]

        # Record failures / help usage on the weak category.
        for pid in weak_tasks[:2]:
            db.execute(
                "INSERT INTO livecoding_progress(problem_id, status, attempts, used_help) "
                "VALUES(?,?,?,?)",
                (pid, "attempted", 4, 1),
            )

        cfg = lc.Settings(daily_target=5, difficulty_mix="mixed")
        lc.assign(db, self.bank, "day-adapt", cfg)
        ids = lc.summary(db, self.bank, "day-adapt")["plan"]["problem_ids"]
        self.assertEqual(len(ids), 5)
        cats = [self.bank[pid]["category"] for pid in ids]
        self.assertIn(
            weak_cat, cats, f"weak category {weak_cat} must be in plan {cats}"
        )
        self.assertGreaterEqual(
            len(set(cats)),
            3,
            f"plan must span >=3 categories, got {cats}",
        )

        # Exhaust unsolved tasks: only hard-solved repeats remain eligible.
        db.execute("DELETE FROM livecoding_progress")
        for pid in self.bank:
            db.execute(
                "INSERT INTO livecoding_progress"
                "(problem_id, status, attempts, used_help, best_seconds) "
                "VALUES(?,?,?,?,?)",
                (pid, "solved", 1, 0, 60),
            )
        hard = weak_tasks[:2]
        for pid in hard:
            db.execute(
                "UPDATE livecoding_progress "
                "SET attempts=3, used_help=1, best_seconds=1200 "
                "WHERE problem_id=?",
                (pid,),
            )
        db.execute("DELETE FROM day_livecoding WHERE day_id=?", ("day-hard",))
        lc.assign(
            db,
            self.bank,
            "day-hard",
            lc.Settings(daily_target=5, difficulty_mix="mixed"),
        )
        ids2 = lc.summary(db, self.bank, "day-hard")["plan"]["problem_ids"]
        self.assertTrue(ids2)
        cats2 = [self.bank[pid]["category"] for pid in ids2]
        self.assertIn(
            weak_cat,
            cats2,
            f"hard repeat category {weak_cat} must be in plan {cats2}",
        )
        self.assertTrue(
            any(pid in ids2 for pid in hard),
            f"expected a hard repeat in plan {ids2}",
        )

    def test_progress_js_no_manual_practice_card(self):
        text = (ROOT / "app" / "static" / "progress.js").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("Практика по навыку", text)
        self.assertNotIn("Подобрать задание", text)
        self.assertIn("Очередь навыков", text)
        self.assertIn("Целевые компетенции и вклад занятий", text)


if __name__ == "__main__":
    unittest.main()
