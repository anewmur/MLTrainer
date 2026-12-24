"""Step 11.3 contracts: clean assistant chat and task-screen UI cleanup."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import main, extras, assistant_api, livecoding
from test_step4 import route


def grade_response(meta, fraction=1):
    context = json.loads(meta["messages"][-1]["content"])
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
        feedback="Принято",
        needs_review=False,
        contradictions=[],
    )


class Step113Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.object(main, "DB", Path(tmp.name) / "progress.sqlite")
        env.start()
        self.addCleanup(env.stop)
        main.open_day()
        route("/api/ai/settings")(
            assistant_api.Config(
                enabled=True,
                model="example",
                endpoint="https://example.org/v1/chat/completions",
            )
        )
        self.send = route("/api/ai/send")
        self.preview = route("/api/ai/preview")
        self.tasks = main.snapshot()["tasks"]

    def test_chat_with_item_keeps_history_per_task(self):
        ids = [
            tid
            for tid, t in self.tasks.items()
            if t.get("pool") == "practice" and t["type"] in ("single", "predict", "code")
        ]
        self.assertGreaterEqual(len(ids), 2)
        first_id, second_id = ids[0], ids[1]

        with patch.object(assistant_api, "send", return_value=("Ответ 1", {})) as mocked:
            result = self.send(
                extras.Question(
                    kind="chat",
                    item=first_id,
                    question="Первый?",
                    selection="Мой ответ\n42",
                )
            )
            self.assertEqual(result["reply"], "Ответ 1")
            first_user = json.loads(mocked.call_args.args[0]["messages"][-1]["content"])
            self.assertIn("condition", first_user)
            self.assertIn("42", first_user.get("selection", ""))

        with patch.object(assistant_api, "send", return_value=("Ответ 2", {})) as mocked:
            self.send(
                extras.Question(
                    kind="chat",
                    item=first_id,
                    question="Второй?",
                    selection="",
                )
            )
            msgs = mocked.call_args.args[0]["messages"]
            self.assertEqual(msgs[-3], {"role": "user", "content": "Первый?"})
            self.assertEqual(msgs[-2], {"role": "assistant", "content": "Ответ 1"})
            self.assertIn("Второй?", msgs[-1]["content"])

        with patch.object(assistant_api, "send", return_value=("Ответ 3", {})) as mocked:
            self.send(
                extras.Question(
                    kind="chat",
                    item=second_id,
                    question="Другой?",
                    selection="",
                )
            )
            text = json.dumps(mocked.call_args.args[0], ensure_ascii=False)
            self.assertNotIn("Первый?", text)
            self.assertNotIn("Ответ 1", text)

    def test_chat_livecoding_includes_selection(self):
        pid = next(iter(livecoding.get_bank(main.ROOT / "livecoding/bank.yaml")))
        item = "livecoding:" + pid
        with patch.object(assistant_api, "send", return_value=("Подсказка по коду", {})) as mocked:
            self.send(
                extras.Question(
                    kind="chat",
                    item=item,
                    question="Почему не проходит?",
                    selection="def solve(x): return x",
                )
            )
            user_body = json.loads(mocked.call_args.args[0]["messages"][-1]["content"])
            self.assertIn("condition", user_body)
            self.assertIn("def solve(x)", user_body.get("selection", ""))

    def test_grade_written_and_review_still_work(self):
        for kind in ("written", "review"):
            tid = next(
                (
                    k
                    for k, t in self.tasks.items()
                    if t["type"] == kind and t.get("pool") == "practice" and t.get("rubric")
                ),
                None,
            )
            if not tid:
                continue
            with self.subTest(task_type=kind, task_id=tid):
                task = self.tasks[tid]
                main.submit(
                    tid,
                    main.Submission(answer="Подробный ответ.", revision=task["revision"]),
                )
                aid = next(
                    h["aid"]
                    for h in route("/api/study")()["history"]
                    if h["item"].split("@")[0] == tid
                )
                req = extras.Question(kind="grade", item=tid, attempt=aid)
                meta = self.preview(req)
                valid = grade_response(meta)
                usage = {"prompt_tokens": 10, "completion_tokens": 5}
                with patch.object(
                    assistant_api, "send", return_value=(json.dumps(valid), usage)
                ):
                    result = self.send(req)
                self.assertEqual(result["review"]["items"][0]["fraction"], 1)
                self.assertIn("quotes", result["review"]["items"][0])

    def test_static_ui_cleanup(self):
        root = Path(__file__).parent / "app" / "static"
        assistant = (root / "assistant.js").read_text(encoding="utf-8")
        for forbidden in (
            "Справка",
            "Намёк",
            "Другой пример",
            "Объяснить выделение",
            "Добавить три последние реплики",
            "раскрыла решение",
            "Письменные ответы",
        ):
            self.assertNotIn(forbidden, assistant)
        self.assertIn("Отправить", assistant)
        self.assertIn("shiftKey", assistant)
        self.assertIn("isComposing", assistant)
        self.assertIn(".reverse()", assistant)

        live = (root / "livecoding.js").read_text(encoding="utf-8")
        self.assertNotIn("Исходный код", live)
        self.assertNotIn("Подсказка", live)
        for kept in ("Развернуть редактор", "Запустить", "Проверить", "Показать решение"):
            self.assertIn(kept, live)

        app = (root / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("Исходный код", app)
        self.assertNotIn('btn("Подсказка "', app)
        self.assertIn("answer-editor", app)

        css = (root / "app.css").read_text(encoding="utf-8")
        self.assertIn(".answer-editor", css)
        self.assertIn(".ai-chat", css)


if __name__ == "__main__":
    unittest.main()
