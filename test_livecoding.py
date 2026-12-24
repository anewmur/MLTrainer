import sqlite3
from contextlib import contextmanager
from unittest.mock import patch
from fastapi import APIRouter
import unittest
from collections import Counter
from pathlib import Path

from app import livecoding as lc, check_worker


class Livecoding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = lc.load_bank(Path(__file__).parent / "livecoding/bank.yaml")

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE preferences(name TEXT PRIMARY KEY, value TEXT)")
        lc.migrate(self.db)

    def test_bank(self):
        counts = Counter(p["difficulty"] for p in self.bank.values())
        self.assertGreaterEqual(len(self.bank), 48)
        self.assertGreaterEqual(counts["easy"], 15)
        self.assertGreaterEqual(counts["medium"], 15)
        for pid,p in self.bank.items():
            with self.subTest(pid=pid):
                compile(p["starter"],pid,"exec")
                cases = check_worker.check({"source":p["solution"],"check":p["check"]})
                self.assertTrue(cases and all(c["passed"] for c in cases),cases)

    def test_plan(self):
        cfg=lc.Settings()
        lc.assign(self.db,self.bank,"a",cfg)
        ids=lambda:lc.summary(self.db,self.bank,"a")["plan"]["problem_ids"]
        first=ids()
        self.assertEqual(len(first),5)
        lc.assign(self.db,self.bank,"a",cfg)
        self.assertEqual(ids(),first)
        lc.assign(self.db,self.bank,"a")
        self.assertEqual(len(set(ids())),6)
        self.assertEqual(ids()[:5],first)
        lc.help_used(self.db,first[0])
        lc.record(self.db,first[0],lc.Draft(code="x"),True)
        self.assertEqual(lc.summary(self.db,self.bank,"a")["stats"]["helped"],1)


    def test_stats(self):
        pid = next(iter(self.bank))
        category = self.bank[pid]["category"]
        total = sum(1 for p in self.bank.values() if p["category"] == category)
        def stats():
            data = lc.summary(self.db,self.bank)
            self.assertNotIn("solution",data["problems"][0])
            return data["stats"]["by_category"][category]
        self.assertEqual(stats(),dict(total=total,unsolved=total,solved=0,errors=0,clean=0,helped=0,untouched=total))
        for ok,sec in [(False,3),(True,20),(True,15),(False,1)]:
            lc.record(self.db,pid,lc.Draft(code="x",seconds=sec),ok)
            if sec == 3:
                self.assertEqual(stats()["errors"],1)
        self.assertEqual(stats(),dict(total=total,unsolved=total-1,solved=1,errors=0,clean=1,helped=0,untouched=total-1))
        data = lc.summary(self.db,self.bank)
        self.assertEqual(data["stats"]["streak"],1)
        self.assertEqual(data["problems"][0]["best_seconds"],15)
        self.assertEqual(data["problems"][0]["attempts"],4)

    def test_routes(self):
        @contextmanager
        def database(write=True):
            yield self.db

        router = APIRouter()
        def mount(r):
            routes.update({route.path: route.endpoint for route in r.routes})
        routes = {}
        router.include_router = mount
        lc.install(router,database,lambda p,code: {"log":code},Path(__file__).parent)
        pid = next(iter(self.bank))
        path = "/api/livecoding/{problem_id}/"
        body = lc.Draft(code=self.bank[pid]["solution"],seconds=20)
        self.assertEqual(routes[path+"trial"](pid,body)["log"],body.code)
        self.assertFalse(self.db.execute("SELECT * FROM livecoding_progress").fetchone())
        with patch.object(lc.docker_runtime,"execute_json",
                          side_effect=lambda worker,payload: check_worker.check(payload)):
            result = routes[path+"check"](pid,body)
        self.assertEqual(result["verdict"]["result"],"passed")
        self.assertEqual(result["progress"]["stats"]["solved"],1)

    def test_old_profile(self):
        self.db.execute("CREATE TABLE submission_receipts(operation TEXT)")
        self.db.execute("INSERT INTO submission_receipts VALUES ('old')")
        lc.migrate(self.db)
        self.assertEqual(self.db.execute("SELECT * FROM submission_receipts").fetchone(),("old",))
