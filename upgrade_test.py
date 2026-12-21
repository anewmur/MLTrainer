"""Use only the original Step3 archive, generating an isolated profile, never a user's DB."""

from pathlib import Path
import tempfile
import hashlib
import zipfile
import subprocess
import sys
import os
import sqlite3
import shutil
from contextlib import closing
from playwright.sync_api import sync_playwright
from smoke_test import ROOT, start, stop, request

ARCHIVE = ROOT.parent / "MLTrainer-Step3-Day1.zip"
DIGEST = "5faf40913293fd0cf2fdf7b7b7077e44144abc2ccb8a55c403731d2b632216d7"


def run():
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == DIGEST
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(ARCHIVE) as z:
            z.extractall(folder)
        home = Path(folder) / "MLTrainer"
        db = home / "userdata" / "progress.sqlite"
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
from app import main
main.course_data()
main.submit("default-choice",main.Submission(revision=1,answer=["call"]))
main.submit("default-fix",main.Submission(revision=1,answer="def old_draft(): pass"))
main.submit("collections-cost",main.Submission(revision=1,answer="Старый письменный ответ"))
main.submit("default-theory",main.Submission())
""",
            ],
            cwd=home,
            env={
                **os.environ,
                "MLTRAINER_HOME": str(home),
                "MLTRAINER_PROFILE": str(db.parent),
            },
            check=True,
        )

        def snapshot(path):
            with closing(sqlite3.connect(path)) as c:
                return [
                    c.execute(sql).fetchall()
                    for sql in (
                        "SELECT * FROM progress ORDER BY item",
                        "SELECT item,answer,score,created_at FROM attempts ORDER BY id",
                        "SELECT * FROM practice_clock ORDER BY skill",
                    )
                ]

        old = snapshot(db)
        shutil.copytree(ROOT / "courses", home / "courses", dirs_exist_ok=True)
        server = start(home)
        try:
            course = request("/api/course")
            (backup,) = (db.parent / "backups").glob("before-4.1-*.sqlite")
            assert snapshot(backup) == old == snapshot(db)
            with closing(sqlite3.connect(backup)) as c:
                assert not c.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='practice_issues'"
                ).fetchone()
            fresh = request("/api/reload", {})
            assert fresh["days"][0]["progress"] == course["days"][0]["progress"] > 0
            assert snapshot(db) == old
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel="chrome", headless=True, args=["--no-proxy-server"]
                )

                def open_clean_page():
                    p = browser.new_page(viewport={"width": 1440, "height": 920})
                    p.set_default_timeout(7000)
                    p.goto("http://127.0.0.1:18763")
                    p.locator(".cm-content").first.wait_for()
                    return p

                p = open_clean_page()
                assert "old_draft" in p.locator(".cm-content").first.inner_text()
                assert "[1, 2]" in p.locator("#task-default-choice").inner_text()

                def click(text):
                    p.get_by_role("button", name=text, exact=True).first.click()

                click("Объясни ошибку")
                p.locator("dialog[open]").get_by_text(
                    "не отправлен", exact=False
                ).wait_for()
                click("Закрыть")
                click("Следующий вариант")
                card = p.locator("#task-default-choice-b")
                card.wait_for()
                assert not p.locator("#task-default-choice").count()
                # Choice order is shuffled. Deliberately submit "1", never the correct "2".
                card.locator('input[value="one"]').check()
                click("Проверить")
                p.get_by_text(
                    "Новых вариантов в этом семействе нет.", exact=True
                ).wait_for()
                p.reload()
                card.wait_for()
                click("Повторить этот вариант")
                p.get_by_text(
                    "Новых вариантов в этом семействе нет.", exact=True
                ).wait_for(state="hidden")
                assert not card.locator("input:checked").count()
                before = snapshot(db)
                p.locator(".cm-content").first.click()
                p.keyboard.press("Control+a")
                p.keyboard.insert_text("def unfinished_code(): pass")
                p.get_by_role("button", name="Словарь и множество", exact=False).click()
                field = p.locator("#task-collections-cost textarea").first
                assert field.input_value() == "Старый письменный ответ"
                field.fill("Недописанный ответ 42")
                p.wait_for_timeout(900)
                p.close()
                assert before == snapshot(db)
                path = home / "courses" / "ML-Engineer" / "day-01" / "chapter.yaml"
                path.write_text("sections: [", encoding="utf-8")
                request("/api/reload", {}, expected=422)
                stop(server)
                server = start(home)
                p = open_clean_page()
                assert "unfinished_code" in p.locator(".cm-content").first.inner_text()
                p.locator("#task-default-choice-b").wait_for()
                assert not p.locator("#task-default-choice").count()
                p.get_by_role("button", name="Словарь и множество", exact=False).click()
                assert (
                    p.locator("#task-collections-cost textarea").first.input_value()
                    == "Недописанный ответ 42"
                )
                assert before == snapshot(db)
                assert (
                    len(list((db.parent / "backups").glob("before-4.1-*.sqlite"))) == 1
                )
                request("/api/item/identity-predict", dict(revision=1, answer="1"))
                with closing(sqlite3.connect(db)) as conn, conn:
                    conn.execute(
                        "UPDATE practice_clock SET completed_at=datetime('now','-73 hours') WHERE skill='identity'"
                    )
                click("Контроль")
                p.get_by_role("button", name="Начать · доступно", exact=False).click()
                p.get_by_text("Сдать ответ", exact=True).wait_for()
                p.reload()
                p.get_by_text("Сдать ответ", exact=True).wait_for()
                assert p.locator("#side").inner_text().strip() == ""
                assert not p.get_by_text("Подсказка", exact=False).count()
                request("/api/course", expected=409)
                p.locator("#page textarea").fill("3 2 3")
                p.once("dialog", lambda dialog: dialog.accept())
                click("Сдать ответ")
                p.get_by_text("Верно", exact=True).wait_for()
                click("Занятие")
                p.locator(".cm-content").first.wait_for()
                browser.close()
            print("STEP3 UPGRADE + UI A/B + RESTART + INVALID IMPORT OK")
        finally:
            stop(server)


if __name__ == "__main__":
    run()
