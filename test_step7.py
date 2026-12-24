"""Offline contracts. The live provider and Windows account are never accessed."""

from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import copy, os, shutil, json
from fastapi import HTTPException
from app import (
    main,
    extras,
    llm,
    assistant_api as ai,
    quality,
    variants,
    projects,
)
from test_step4 import route

Q = extras.Question
usage = {"prompt_tokens": 120, "completion_tokens": 45}


def response(meta, fraction=1):
    context = json.loads(meta["messages"][1]["content"])
    return dict(
        attempt_id=context["attempt_id"],
        rubric_revision=context["rubric_revision"],
        items=[
            dict(
                id=r["id"],
                fraction=fraction,
                evidence_ids=["p1"] if fraction else [],
                reason="Ответ проверен",
            )
            for r in context["criteria"]
        ],
        feedback="Пояснение",
        needs_review=False,
        contradictions=[],
    )


class Step7(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "course"
        shutil.copytree(Path(__file__).parent/"fixtures/ML-Engineer",self.folder)
        for obj, name, value in [
            (main, "DB", self.root / "db.sqlite"),
            (main, "COURSE", self.folder),
            (llm, "vault", None),
            (llm, "request", None),
        ]:
            p = patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.data = main.open_day()
        self.ask = route("/api/ai/send")
        self.preview = route("/api/ai/preview")
        self.cfg = route("/api/ai/settings")
        self.cfg(ai.Config(enabled=True))

    def ready(self, q):
        meta = self.preview(q)
        return meta

    def writing(self):
        main.submit(
            "collections-cost",
            main.Submission(answer="Значение «не равно».\nif x is None:", revision=1),
        )
        aid = route("/api/study")()["history"][0]["aid"]
        return Q(kind="grade", item="collections-cost", attempt=aid)

    def test_preview_minimal_and_redaction(self):
        q = Q(
            kind="reference",
            item="default-fix",
            question="merge? sk-" + "A" * 20 + " C:\\Users\\Learner\\file",
            selection="Hidden",
            include_history=True,
        )
        meta = self.ready(q)
        content = json.loads(meta["messages"][1]["content"])
        self.assertEqual(list(content), ["question"])
        self.assertIn("Learner", str(meta))
        self.assertNotIn("AAAA", str(meta))
        self.assertNotIn("Hidden", str(meta))
        self.assertNotIn(
            "check",
            json.dumps(
                self.ready(Q(kind="help", item="default-fix", question="почему?"))[
                    "messages"
                ],
                ensure_ascii=False,
            ),
        )
        self.assertEqual(
            self.ready(Q(kind="hint", item="lab:compose", question="help"))["factor"], 1
        )

    def test_enabled_and_budget(self):
        with patch.object(ai, "send", return_value=("Ответ", usage)) as call:
            q = Q(kind="reference", question="А?")
            self.ready(q)
            q.question = "Б?"
            self.assertEqual(self.ask(q)["reply"], "Ответ")
            call.reset_mock()
            self.cfg(ai.Config(enabled=True, budget=0.0000001))
            self.ready(q)
            self.assertRaises(HTTPException, self.ask, q)
            self.cfg(ai.Config(enabled=True, budget=0.1, output_price=0))
            self.ready(q)
            self.assertRaises(HTTPException, self.ask, q)
            self.cfg(ai.Config())
            self.ready(q)
            self.assertRaises(HTTPException, self.ask, q)
            call.assert_not_called()
            self.cfg(ai.Config(enabled=True))
            self.ready(q)
            out = self.ask(q)
            self.assertAlmostEqual(out["cost"], (120 * 0.3 + 45 * 1.2) / 1e6)
            call.assert_called_once()

    def test_graded_snapshot_invalid_reply_and_dispute(self):
        q = self.writing()
        route("/api/note/{item}")(
            "collections-cost@1", extras.Note(draft="другой черновик")
        )
        meta = self.ready(q)
        self.assertNotIn("другой черновик", str(meta))
        valid = response(meta)
        bad = copy.deepcopy(valid)
        bad["items"][0]["evidence_ids"] = ["p100"]
        with patch.object(ai, "send", return_value=(json.dumps(bad), usage)):
            rejected = self.ask(q)
            self.assertIn("warning", rejected)
            with main.database(write=False) as conn:
                self.assertEqual(conn.execute("SELECT reply FROM ai_calls ORDER BY id DESC").fetchone()[0], json.dumps(bad))
            self.assertTrue(route("/api/ai/reviews")()[0]["pending"])
        self.ready(q)
        with patch.object(ai, "send", return_value=(json.dumps(valid), usage)):
            result = self.ask(q)
            self.assertEqual(
                result["review"]["items"][0]["quotes"], ["Значение «не равно»."]
            )
        route("/api/dispute/{attempt}")(
            q.attempt, extras.Note(reason="Пропущено отрицание")
        )
        meta = self.ready(q)
        with patch.object(
            ai, "send", return_value=(json.dumps(response(meta, 0)), usage)
        ):
            self.ask(q)
        rows = route("/api/ai/reviews")()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["previous"][0]["score"], 1)
        self.assertEqual(rows[0]["score"], 0)
        self.assertFalse(rows[0]["pending"])
        self.assertRaises(HTTPException, self.preview, q)

    def test_fragments_and_validation(self):
        raw = 'Первая строка\r\nвторая.\n\n~~~python\nif not x:\n    print("нет")\n~~~'
        snippets, spans = ai.fragment(raw)
        self.assertEqual(snippets["p3"], '    print("нет")')
        for k, (a, b) in spans.items():
            self.assertEqual(raw[a:b], snippets[k])
        body = dict(
            fragments=snippets,
            _offsets=spans,
            _reference="эталон",
            attempt_id="a3",
            rubric_revision=2,
            criteria=[
                dict(id="r", points=100, full="условие", half="часть", critical=True)
            ],
        )
        meta = {"messages": [None, dict(content=json.dumps(body))]}
        answer = response(meta, 0.5)
        self.assertEqual(ai.grade(json.dumps(answer), body)[0], 0.49)
        for change in (
            dict(attempt_id="a4"),
            dict(rubric_revision=3),
            dict(items=[]),
            dict(needs_review=True),
            dict(items=answer["items"] * 2),
        ):
            self.assertRaises(
                HTTPException, ai.grade, json.dumps({**answer, **change}), body
            )
        del body["criteria"][0]["half"]
        self.assertRaises(HTTPException, ai.grade, json.dumps(answer), body)

    def test_timeout_and_unavailable(self):
        q = self.writing()
        self.ready(q)
        with patch.object(
            ai, "send", side_effect=HTTPException(504, "Таймаут")
        ) as call:
            self.assertRaises(HTTPException, self.ask, q)
            call.assert_called_once()
        stats = route("/api/ai")()
        self.assertEqual(stats["unknown"], 1)
        self.assertTrue(route("/api/ai/reviews")()[0]["pending"])
        self.assertRaises(
            HTTPException,
            self.preview,
            Q(item="default-fix", kind="grade", attempt=q.attempt),
        )

    def test_context_and_factors(self):
        with patch.object(ai, "send", return_value=("Тестовая реплика", usage)):
            for kind, factor in [
                ("reference", 1),
                ("hint", 0.75),
                ("error", 0.5),
                ("help", 0.25),
            ]:
                q = Q(item="default-choice", kind=kind, question="Как?")
                self.assertEqual(self.ready(q)["factor"], factor)
                self.ask(q)
                main.submit(q.item, main.Submission(answer=["def"], revision=1))
                self.assertEqual(route("/api/study")()["history"][0]["factor"], factor)
            m = self.ready(
                Q(
                    item="default-choice",
                    kind="help",
                    question="Дальше?",
                    include_history=True,
                )
            )
            self.assertIn("Тестовая реплика", str(m))
            self.assertNotIn("Тестовая реплика", str(self.ready(self.writing())))
            self.assertNotIn(
                "Тестовая реплика",
                str(
                    self.ready(
                        Q(
                            item="default-fix",
                            kind="help",
                            question="Почему?",
                            include_history=True,
                        )
                    )
                ),
            )

    def test_control_block(self):
        q = Q(item="default-choice", kind="help", question="test")
        self.ready(q)
        with patch.object(main.exam, "active", return_value=True):
            for fn, args in [
                (self.preview, [q]),
                (self.ask, [q]),
                (route("/api/ai"), []),
                (route("/api/quality"), []),
            ]:
                self.assertRaises(HTTPException, fn, *args)

    def test_quality_snapshot_and_stale(self):
        def scoped(trace=None, scope=""):
            return main.snapshot(trace, scope)

        report = quality.inspect_content(self.folder, "day-01", scoped, False, {})
        self.assertTrue(report)
        old = quality.stamp(self.folder, "day-01")[0]
        (self.folder/"day-01"/"extra.md").write_text("test",encoding="utf8")
        self.assertNotEqual(old, quality.stamp(self.folder, "day-01")[0])
        self.assertFalse(route("/api/study")()["history"])

    def test_quality_negative_cases(self):
        def scoped(trace=None, scope=""):
            data = main.snapshot(trace, scope)
            t = data["tasks"]["default-fix"]
            t["quality_variants"] = dict(
                reference="ref", negatives=[["bad1", ["a"]], ["bad2", ["b"]]]
            )
            t["project"] = dict(
                checks=[dict(id=x, kind="io", critical=True) for x in ("a", "b")]
            )
            return data

        def verdict(p, a):
            return dict(
                result="passed" if a == "ref" else "failed",
                cases=[dict(passed=a != "bad1"), dict(passed=a != "bad2")],
            )

        with (
            patch.object(projects, "run", side_effect=verdict) as mocked,
            patch.object(
                quality.docker_runtime,
                "run_isolated",
                side_effect=HTTPException(503, "offline"),
            ),
        ):
            lines = quality.inspect_content(self.folder, "", scoped, True, {})
            self.assertEqual(mocked.call_count, 3)
            self.assertEqual(
                len(
                    [
                        r
                        for r in lines
                        if r["label"] == "default-fix" and r["status"] == "ok"
                    ]
                ),
                3,
            )
            self.assertFalse(route("/api/study")()["history"])

    def test_author_confirmation(self):
        reveal = route("/api/quality/reveal")
        self.assertRaises(HTTPException, reveal, "", False)
        rows = reveal("", True)
        self.assertTrue(rows)
        with main.database() as conn:
            self.assertIn(rows[0]["family"], variants.used_families(conn))
            self.assertFalse(
                conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            )


class OfflineAdapterTests(TestCase):
    def test_wire_and_no_retries(self):
        with (
            patch.dict(os.environ, {"MLTRAINER_API_KEY": "test-credential"}),
            patch.object(llm, "vault", return_value="test-credential") as vault,
            patch.object(llm.http.client, "HTTPSConnection") as client,
        ):
            conn = client.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(
                {
                    "choices": [
                        {"finish_reason": "stop", "message": {"content": "Готово"}}
                    ],
                    "usage": usage,
                }
            ).encode()
            self.assertRaises(HTTPException, llm.chat, {}, False)
            vault.assert_not_called()
            self.assertEqual(
                llm.chat({"model":"test","_endpoint":"https://example.org/chat/completions"}, True), ("Готово", usage)
            )
            method, path, payload, headers = conn.request.call_args.args
            self.assertEqual((method, path), ("POST", "/chat/completions"))
            self.assertNotIn(b"test-credential", payload)
            self.assertEqual(headers["Authorization"], "Bearer test-credential")
            response.status = 302
            self.assertRaises(HTTPException, llm.chat, {"model":"test","_endpoint":"https://example.org/chat/completions"}, True)
            self.assertEqual(conn.request.call_count, 2)
            response.status = 200
            conn.getresponse.side_effect = TimeoutError()
            with self.assertRaises(HTTPException) as e:
                llm.chat({"model":"test","_endpoint":"https://example.org/chat/completions"}, True)
            self.assertEqual(e.exception.status_code, 504)
            self.assertEqual(conn.request.call_count,3)
            self.assertEqual(client.call_args.args[0], "example.org")
