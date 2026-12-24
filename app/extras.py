from urllib.parse import quote
from fastapi.responses import FileResponse
from . import projects, ai_routes, quality
import csv
import io
import json
import sqlite3
import zipfile

from fastapi import HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import exam, study, variants, review


MEDIA = {".svg",".png",".jpg",".jpeg",".webp",".mp4",".webm"}

def media_url(folder, path):
    return "/api/media/" + quote(path.relative_to(folder.parent.resolve()).as_posix())


def validate_svg(path):
    from xml.etree import ElementTree as ET
    try:
        svg = ET.parse(path)
    except ET.ParseError as exc:
        raise ValueError("Некорректный SVG") from exc
    for tag in svg.iter():
        if tag.tag.split("}")[-1].lower() == "script" or any(
            k.split("}")[-1].lower().startswith("on") for k in tag.attrib
        ):
            raise ValueError("Скрипты SVG запрещены")


def media_block(node, folder):
    result = dict(node)
    if node["kind"] == "sequence":
        result["frames"] = [
            media_block(frame, folder) if frame.get("src") else frame
            for frame in node["frames"]
        ]
    if node["kind"] == "media" and node.get("captions"):
        captions = projects.local(folder, node["captions"])
        if (
            captions.suffix.lower() != ".vtt"
            or captions.stat().st_size > 500000
            or not captions.read_text("utf-8-sig").startswith("WEBVTT")
        ):
            raise ValueError("Ожидается локальный файл WebVTT")
        result["captions"] = media_url(folder, captions)
    if node.get("src"):
        path = projects.local(folder, node["src"])
        if path.suffix.lower() not in MEDIA or path.stat().st_size > 16 * 1024**2:
            raise ValueError("Недопустимый формат или размер медиа")
        if path.suffix.lower() == ".svg":
            validate_svg(path)
        result["src"] = media_url(folder, path)
    return result


class Note(BaseModel):
    confidence: str = ""
    deferred: bool = False
    reason: str = ""
    memo: str = ""
    unsure: bool = False
    bookmark: bool = False
    draft: str | list[str] | None = None


class Interval(BaseModel):
    id: str
    section: str
    category: str
    day: str
    seconds: int = Field(ge=1, le=300)


class Question(BaseModel):
    item: str = ""
    question: str = ""
    selection: str = ""
    kind: str
    attempt: int = 0
    section: str = ""
    include_history: bool = False


def available(conn):
    if exam.active(conn):
        raise HTTPException(409, "Эта функция доступна после окончания контроля.")


def task_for(conn, data, item):
    t = data["tasks"].get(item)
    if not t or t["pool"] != "practice" or not variants.current(conn, t):
        raise HTTPException(404, "Нет выданного задания")
    return t


def install(app, database, cached, view, snapshot, db, static, course):
    app.mount("/static", StaticFiles(directory=static), name="static")

    @app.get("/api/media/{path:path}")
    def media(path: str):
        try:
            prefix = course.name + "/"
            file = projects.local(course, path[len(prefix):] if path.startswith(prefix) else path)
            if file.suffix.lower() not in MEDIA | {".vtt"} or not file.is_file():
                raise ValueError
        except (ValueError, OSError):
            raise HTTPException(404, "Медиафайл недоступен")
        return FileResponse(file)


    @app.post("/api/folder")
    def open_folder():
        import os

        if os.name != "nt":
            raise HTTPException(503, "Открытие папки доступно только в Windows")
        os.startfile(str(course.resolve()))
        return {"ok": True}

    @app.get("/api/study")
    def dashboard():
        with database(write=False) as conn:
            available(conn)
            return study.dashboard(conn, cached(conn))

    @app.post("/api/note/{item}")
    def note(item: str, body: Note):
        with database() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO notes VALUES(?,?)",
                (item, body.model_dump_json()),
            )
        return {"ok": True}

    @app.get("/api/clock")
    def clock_info():
        # Also available on resuming an exam. No lesson or answer data.
        with database(write=False) as conn:
            return dict(
                profile=conn.execute(
                    "SELECT value FROM preferences WHERE name='profile_id'"
                ).fetchone()[0],
                totals=dict(
                    conn.execute("SELECT day,SUM(seconds) FROM ticks GROUP BY day")
                ),
            )

    @app.post("/api/clock")
    def clock(body: Interval):
        with database() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO ticks VALUES (?,?,?,?,?)",
                (body.id, body.section, body.category, body.seconds, body.day),
            )
        return {"ok": True}

    @app.post("/api/next/{slot}")
    def extra(slot: str):
        with database() as conn:
            available(conn)
            data = cached(conn)
            spec = data["slots"].get(slot)
            if not spec:
                raise HTTPException(404, "Раздел обновлён")

            candidates = review.pool(
                conn, data, spec["skill"], spec["type"], spec["difficulty"]
            )
            task = next(iter(review.ordered(conn, candidates, slot)), None)
            if not task:
                raise HTTPException(
                    409,
                    "Свежие задания закончились. Можно повторить текущее или пополнить банк.",
                )
            conn.execute(
                "INSERT INTO reserve VALUES (?,?,?)", (slot, task["family"], task["id"])
            )
            variants.issue(conn, slot, task, "reserve")
            return view(conn, data)

    @app.post("/api/reveal/{item}/{level}")
    def reveal(item: str, level: int):
        with database() as conn:
            available(conn)
            task = task_for(conn, cached(conn), item)
            if level == 0:
                content = (
                    task.get("solution") or task.get("reference") or task["explanation"]
                )
                if task.get("correct"):
                    content = (
                        "Верные ответы — "
                        + ", ".join(
                            o["text"]
                            for o in task["options"]
                            if o["id"] in task["correct"]
                        )
                        + "\n"
                        + content
                    )
            elif 1 <= level <= len(task.get("hints", [])):
                content = task["hints"][level - 1]
            else:
                raise HTTPException(422, "Нет такой подсказки")
            study.assist(
                conn,
                variants.task_key(task),
                0 if not level else 0.75 if level == 1 else 0.5,
            )
            return dict(text=content)

    @app.get("/api/export/{kind}")
    def export(kind: str):
        with database(write=False) as conn:
            available(conn)
            data = cached(conn)
            state = study.dashboard(conn, data)
            if kind == "report":
                return dict(text=study.markdown_report(state, view(conn, data)))
            if kind == "csv":
                output = io.StringIO()
                writer = csv.writer(output)
                keys = ["item", "at", "skill", "type", "score", "factor", "pending"]
                writer.writerow(keys)
                for row in state["history"]:
                    writer.writerow(
                        [
                            (
                                "'" + str(row[k])
                                if str(row[k]).startswith(("=", "+", "-", "@"))
                                else row[k]
                            )
                            for k in keys
                        ]
                    )
                return Response("\ufeff" + output.getvalue(), media_type="text/csv")
            if kind == "json":
                return state
        if kind != "backup":
            raise HTTPException(404)
        buf = io.BytesIO()
        from contextlib import closing

        with (
            zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z,
            closing(sqlite3.connect(db)) as source,
            closing(sqlite3.connect(":memory:")) as target,
        ):
            source.backup(target)
            import hashlib

            hashes = {}

            def add(name, payload):
                hashes[name] = hashlib.sha256(payload).hexdigest()
                z.writestr(name, payload)

            add("userdata/progress.sqlite", target.serialize())
            for path in course.rglob("*"):
                if (
                    path.is_file()
                    and path.resolve().is_relative_to(course.resolve())
                    and not any(
                        part.startswith(".") for part in path.relative_to(course).parts
                    )
                ):
                    add(
                        path.relative_to(course.parent.parent).as_posix(),
                        path.read_bytes(),
                    )
            z.writestr("manifest.json", json.dumps({"schema": 1, "sha256": hashes}))
        return Response(
            buf.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": "attachment; filename=MLTrainer-backup.zip"
            },
        )

    ai_routes.install(app, database, cached, available, Question, Note, view)

    quality.install(app, database, snapshot, course, available)
