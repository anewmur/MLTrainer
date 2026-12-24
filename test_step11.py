import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from app import main, exam, study, extras, assistant_api, livecoding
from test_step4 import route


FIXTURE=Path(__file__).parent/"fixtures/step11"


class SessionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env=patch.multiple(main,DB=Path(tmp.name)/"progress.sqlite",COURSE=FIXTURE)
        env.start()
        self.addCleanup(env.stop)

    def test_read_only(self):
        main.course_data()
        self.assertFalse(main.DB.exists())
        with main.database(): pass
        before=main.DB.read_bytes()
        with main.database(write=False) as c:
            changes=c.total_changes
            main.cached(c)
            livecoding.summary(c,livecoding.load_bank(main.ROOT/"livecoding/bank.yaml"),"python-01")
            self.assertEqual(changes,c.total_changes)
            with self.assertRaises(sqlite3.OperationalError):
                c.execute("DELETE FROM cache")
        self.assertEqual(before,main.DB.read_bytes())

    def test_markdown_and_gate(self):
        course=main.open_day()
        self.assertEqual([s["part"] for s in course["days"][0]["sections"]],["live","review","main","main","final"])
        self.assertNotIn("py-hidden",json.dumps(course))
        main.submit("py-default",main.Submission(revision=1,answer=["1"]))
        with main.database() as c:
            c.execute("UPDATE practice_clock SET completed_at=datetime('now','-73 hours')")
        view=main.course_data()
        self.assertEqual(view["due"],1)
        self.assertTrue(view["days"][0]["sections"][2]["locked"])
        with self.assertRaises(HTTPException):
            main.submit("py-default",main.Submission(revision=1,answer=["1"]))
        with main.database() as c:
            rid=exam.begin(c,main.cached(c),exam.Plan())["id"]
        for action in ("leave","abandon"):
            with self.assertRaises(HTTPException) as error:
                route("/api/exam/{rid}/finish")(rid,action)
            self.assertEqual(error.exception.status_code,409)
        with main.database() as c:
            exam.edit(c,rid,exam.Edit(index=0,answer=["2"]))
            exam.finish(c,rid,"submit")
        self.assertEqual(main.course_data()["due"],0)
        self.assertNotIn("locked",main.course_data()["days"][0]["sections"][2])
        self.assertNotIn("py-hidden",main.report("python-01")["text"])

    def test_assistance_report(self):
        main.open_day()
        with main.database() as c:
            bank=livecoding.load_bank(main.ROOT/"livecoding/bank.yaml")
            livecoding.assign(c,bank,"python-01",livecoding.Settings())
            pid=livecoding.summary(c,bank,"python-01")["plan"]["problem_ids"][0]
            self.assertIn("Python",study.dashboard(c,main.cached(c))["domains"])
        route("/api/ai/settings")(assistant_api.Config(enabled=True,model="example",endpoint="http://localhost:9000/v1/chat/completions"))
        with patch.object(assistant_api,"send",return_value=("ответ",{})):
            route("/api/ai/send")(extras.Question(kind="hint",item="livecoding:"+pid,question="Помоги",selection="код"))
        with main.database() as c:
            livecoding.record(c,pid,livecoding.Draft(code="x"),True)
            self.assertEqual(c.execute("SELECT context FROM ai_calls").fetchone()[0],"livecoding:"+pid)
        report=main.report("python-01")["text"]
        self.assertIn("с подсказкой",report)
        self.assertNotIn("example",report)


class StabilizationTests(SessionTests):
    def test_section_titles_and_stable_ids(self):
        day={"id":"lesson-01"}
        first=main.split_sections(day,Path("day-01.md"),"## Произвольная тема\nТекст\n## Основной блок недели\n### Копии\nТекст\n")
        second=main.split_sections(day,Path("day-01.md"),"## Другая тема\nТекст\n## Произвольная тема\nТекст\n## Основной блок недели\n### Копии\nТекст\n")
        self.assertEqual([x["part"] for x in first[:2]],["live","review"])
        for x in first:
            self.assertRegex(x["id"],r"^[a-z0-9_-]{1,64}$")
            self.assertEqual(x["id"],next(z["id"] for z in second if z["title"]==x["title"]))

    def test_planned_minutes_and_gate_without_service_headings(self):
        import shutil
        import yaml
        with tempfile.TemporaryDirectory() as tmp:
            course=Path(tmp)
            shutil.copyfile(main.COURSE/"course.yaml",course/"course.yaml")
            skill=yaml.safe_load((course/"course.yaml").read_text(encoding="utf8"))["skills"][0]["id"]
            (course/"day-01.md").write_text(f"---\nid: lesson-01\norder: 1\ntitle: Проверка\nskills: [{skill}]\nplanned_minutes: 120\n---\n## Произвольная тема\nТеория\n",encoding="utf8")
            with patch.object(main,"COURSE",course):
                data=main.snapshot()
                self.assertEqual(data["days"][0]["planned_minutes"],120)
                self.assertEqual([s["part"] for s in data["days"][0]["sections"]],["live","review","main"])
                with main.database() as c, patch.object(main.exam,"draw",return_value=[1]):
                    view=main.view(c,data)
                self.assertTrue(view["days"][0]["sections"][2]["locked"])
                self.assertEqual([s["part"] for s in view["days"][0]["sections"][:2]],["live","review"])

    def test_fixed_progress_types(self):
        import copy
        main.open_day()
        with main.database() as c:
            data=copy.deepcopy(main.cached(c))
            block=next(b for d in data["days"] for sec in d["sections"] for b in sec["blocks"] if b.get("fixed"))
            original=data["tasks"][block["fixed"]]
            original["rubric"] = []
            original["reference"] = "reference"
            def assigned(issues,data,slot):
                return [original] if slot["id"]==block["id"] else []
            def completed(kind,score,done=1):
                original["type"]=kind
                c.execute("INSERT OR REPLACE INTO progress(item,answer,score,done) VALUES(?,?,?,?)",(main.task_key(original),"[]",score,done))
                result=main.view(c,data)
                return next(b["completed"] for d in result["days"] for sec in d["sections"] for b in sec["blocks"] if b.get("id")==block["id"])
            with patch.object(main,"assigned",side_effect=assigned), patch.object(main.exam,"draw",return_value=[]), patch.object(main.variants,"feedback",return_value={}):
                for kind,score,done,want in [("oral",None,1,1),("oral",None,0,0),("written",None,1,1),("written",0.6,1,1),("written",0.59,1,0),("review",0.6,1,1),("single",0.6,1,0),("single",1,1,1)]:
                    with self.subTest(kind=kind,score=score,done=done):
                        self.assertEqual(completed(kind,score,done),want)

    def test_invalid_ai_settings_do_not_consume_budget(self):
        from app import ai_routes
        main.open_day()
        ask=route("/api/ai/send")
        with main.database() as c:
            bank=livecoding.get_bank(main.ROOT/"livecoding/bank.yaml")
            livecoding.assign(c,bank,"python-01",livecoding.Settings())
            pid=livecoding.summary(c,bank,"python-01")["plan"]["problem_ids"][0]
        for endpoint in ("", "not a url", "http://[bad", "https://example.org:bad"):
            route("/api/ai/settings")(assistant_api.Config(enabled=True,model="example",endpoint=endpoint,budget=1))
            with self.assertRaises(HTTPException) as error:
                ask(extras.Question(kind="hint",item="livecoding:"+pid,question="Помоги",selection=""))
            self.assertEqual(error.exception.status_code,422)
            with main.database(False) as c:
                self.assertEqual(c.execute("SELECT state FROM ai_calls ORDER BY id DESC LIMIT 1").fetchone()[0],"local")
                self.assertEqual(ai_routes.spending(c)["unknown"],0)

    def test_finish_reason_stop(self):
        from app import llm
        response={"choices":[{"finish_reason":"STOP","message":{"content":"готово"}}]}
        with patch.object(llm,"request",return_value=response):
            self.assertEqual(llm.chat({"_endpoint":"https://example.org","model":"test"},True)[0],"готово")

    def test_report_sanitizes_notes(self):
        main.open_day()
        secret="sk-abcdefghijklmnopqrstuvwxyz1234567890"
        with main.database() as c:
            bank=livecoding.get_bank(main.ROOT/"livecoding/bank.yaml")
            livecoding.assign(c,bank,"python-01",livecoding.Settings())
            pid=livecoding.summary(c,bank,"python-01")["plan"]["problem_ids"][0]
            c.execute("INSERT INTO livecoding_progress(problem_id,notes) VALUES(?,?)",(pid,secret))
        text=main.report("python-01")["text"]
        self.assertNotIn(secret,text)
        self.assertIn("[ключ]",text)

    def test_existing_cache_refreshes_old_section_ids(self):
        main.open_day()
        with main.database() as c:
            old=json.loads(c.execute("SELECT payload FROM cache WHERE id=1").fetchone()[0])
            old["days"][0]["sections"][0]["id"]="python-01-live-0"
            c.execute("UPDATE cache SET payload=? WHERE id=1",(json.dumps(old),))
            main._course_cache.pop(main.DB,None)
            data=main.cached(c)
            self.assertEqual(data["days"][0]["sections"][0]["id"],"python-01-live")
