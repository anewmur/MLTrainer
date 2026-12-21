"""Optional end-to-end checks in a disposable profile."""
from pathlib import Path
import tempfile
import shutil
from playwright.sync_api import sync_playwright
from smoke_test import ROOT, start, stop, request

with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    for folder in ("courses","livecoding"):
        shutil.copytree(ROOT/folder,home/folder)
    server=start(home)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True)
            page=browser.new_page(viewport={"width":1440,"height":920})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:18763")
            def click(name):
                page.get_by_role("button",name=name,exact=True).click(timeout=6000)
            click("Начать занятие")
            click("+ Ещё задача")
            page.get_by_text("0 из 6",exact=True).wait_for(timeout=5000)
            assert page.locator("#menu button").all_text_contents()==["Занятие","Прогресс","Настройки"]
            first=request("/api/livecoding?day_id=python-01")
            pid=first["plan"]["problem_ids"][0]
            title=next(p["title"] for p in first["problems"] if p["id"]==pid)
            click(title)
            page.locator("#page .cm-editor").wait_for()
            click("Подсказка")
            click("Закрыть")
            click("← К задачам")
            page.locator("#toc .topic").first.click()
            page.locator("#page .cm-editor").wait_for()
            page.locator("#page input[type=radio]").first.check()
            click("Проверить")
            page.wait_for_function("()=>document.querySelector('#page .warn,#page .good,#page .card h3')")
            click("Прогресс")
            page.get_by_text("Алгоритмы (Livecoding)").click()
            click("Настройки")
            page.get_by_text("Курс и среда").wait_for()
            click("Отчёт за занятие")
            page.locator("dialog pre").wait_for()
            assert not errors,errors
            browser.close()
            print("Chrome Step 11 OK")
    finally:
        stop(server)
