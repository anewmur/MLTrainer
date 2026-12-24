from contextlib import closing, contextmanager
from pathlib import Path
import base64
import json
import hashlib
import os
import re
import sqlite3
import secrets
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field
import yaml

from . import (
    plans,
    criteria,
    livecoding, extras, workshops, assistant_api,
    control,
    study,
    projects,
    variants,
    profile,
    exam,
    review,
)
from .runner import validate_check
from .variants import task_key
from collections import defaultdict

ROOT = Path(os.environ.get("MLTRAINER_HOME", Path(__file__).resolve().parents[1]))
COURSE = ROOT / "courses" / "ML-Engineer"
DB = Path(os.environ.get("MLTRAINER_PROFILE", ROOT / "userdata")) / "progress.sqlite"
STATIC = Path(__file__).parent / "static"
markdown = MarkdownIt("commonmark", {"html": False}).enable("table")
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    with database() as conn:
        cached(conn)
    yield
    from .compose_labs import shutdown

    shutdown()


app = FastAPI(lifespan=lifespan)
SESSION_TOKEN = secrets.token_urlsafe(32)
POOLS = {"learn", "practice", "control"}
TASK_TYPES = {
    "single",
    "multi",
    "written",
    "oral",
    "review",
    "code",
    "project",
    "predict",
}


_upgrade_lock = Lock()


def initialize(conn):
    """Only during first open and upgrade. The caller holds the profile migration lock."""
    if conn.execute("PRAGMA database_list").fetchone()[2]:
        profile.before_upgrade(DB)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS author_seen(family TEXT,fingerprint TEXT,PRIMARY KEY(family,fingerprint));
    CREATE TABLE IF NOT EXISTS ai_calls (
        id INTEGER PRIMARY KEY, token TEXT UNIQUE, context TEXT, kind TEXT, attempt INTEGER, model TEXT, prompt_version TEXT,
        question TEXT, reply TEXT, input_tokens INTEGER, output_tokens INTEGER, cost REAL, estimate REAL, state TEXT,
        tariff TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS ai_reviews (
        id INTEGER PRIMARY KEY, attempt INTEGER, score REAL, payload TEXT, reason TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS quality_reports (
        id INTEGER PRIMARY KEY, scope TEXT NOT NULL, digest TEXT NOT NULL, report TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS lab_attempts (id INTEGER PRIMARY KEY, workshop TEXT NOT NULL, answer TEXT NOT NULL, outcome TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS cache (id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS progress (
        item TEXT PRIMARY KEY, answer TEXT, score INTEGER, done INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS slot_assignments (
        slot TEXT NOT NULL, family TEXT NOT NULL UNIQUE,
        PRIMARY KEY (slot, family)
    );
    CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY, item TEXT NOT NULL, answer TEXT NOT NULL,
        score INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    control.migrate(conn)
    study.migrate(conn)
    variants.migrate(conn)
    exam.migrate(conn)
    plans.migrate(conn)
    livecoding.migrate(conn)
    conn.execute("DELETE FROM cache")
    conn.execute(f"PRAGMA user_version={profile.CURRENT_SCHEMA_VERSION}")
    conn.commit()


class Connection(sqlite3.Connection):
    rendered = None


@contextmanager
def database(write: bool = True):
    if write:
        DB.parent.mkdir(parents=True, exist_ok=True)
    target = DB if write or DB.exists() else ":memory:"
    with closing(sqlite3.connect(target, factory=Connection)) as conn, conn:
        with _upgrade_lock:
            if not profile.current(conn):
                if not write and target != ":memory:":
                    raise HTTPException(409,"Нужно обновить профиль при запуске")
                _course_cache.pop(DB, None)
                initialize(conn)
        if not write:
            conn.execute("PRAGMA query_only=ON")
            yield conn
            return
        conn.execute("BEGIN IMMEDIATE")
        if exam.expire(conn):
            data = cached(conn)
            study.checkpoint(conn,data,view(conn,data))
            conn.commit()
            conn.rendered = None
            conn.execute("BEGIN IMMEDIATE")
        prev = conn.execute("SELECT MAX(id) FROM attempts").fetchone()[0]
        yield conn
        if conn.execute("SELECT MAX(id) FROM attempts").fetchone()[
            0
        ] != prev and not exam.active(conn):
            data = cached(conn)
            study.checkpoint(conn, data, conn.rendered or view(conn, data))


def read_yaml(path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except yaml.YAMLError as exc:
        raise ValueError(f"{path.parent.name}/{path.name} — {exc}") from exc


def validate_selector(node):
    if node["pool"] not in POOLS:
        raise ValueError("pool должен быть learn, practice или control")
    if type(node["difficulty"]) is not int or node["difficulty"] not in {1, 2, 3}:
        raise ValueError("difficulty должен быть целым числом от 1 до 3")
    if node["type"] not in TASK_TYPES:
        raise ValueError("Неизвестный тип задания")


def require_text(node, field):
    value = node.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} должен быть непустой строкой")
    return value


def validate_task(node):
    validate_selector(node)
    if type(node["revision"]) is not int or node["revision"] < 1:
        raise ValueError("revision должен быть положительным целым")
    if not isinstance(node["family"], str) or not re.fullmatch(
        r"[a-z0-9_-]{1,64}", node["family"]
    ):
        raise ValueError("Некорректный family")
    require_text(node, "prompt")
    require_text(node, "explanation")
    if node["type"] in {"written", "oral", "review"}:
        if (
            type(node.get("rubric_revision", 1)) != int
            or node.get("rubric_revision", 1) < 1
        ):
            raise ValueError("rubric_revision должен быть положительным целым")
        rubric = node.get("rubric")
        if not isinstance(rubric, list) or not rubric:
            raise ValueError("rubric должен быть непустым списком критериев")
        ids = set()
        total = 0
        for index, row in enumerate(rubric, 1):
            try:
                if not isinstance(row, dict):
                    raise ValueError("критерий должен быть объектом")
                row_id = require_text(row, "id")
                require_text(row, "full")
                if "half" in row:
                    require_text(row, "half")
                if type(row.get("critical", False)) != bool:
                    raise ValueError("critical должен быть логическим")
                points = row.get("points")
                if type(points) is not int or points <= 0:
                    raise ValueError("points должен быть положительным целым")
                if row_id in ids:
                    raise ValueError(f"повторный id {row_id}")
                ids.add(row_id)
                total += points
            except ValueError as exc:
                raise ValueError(f"rubric[{index}] — {exc}") from exc
        if total != 100:
            raise ValueError("Сумма rubric.points должна быть 100")
        node.setdefault("reference", "\n".join(r["full"] for r in rubric))
        require_text(node, "reference")
        if node["type"] == "review":
            require_text(node, "starter")
    hints = node.get("hints", [])
    if (
        not isinstance(hints, list)
        or len(hints) > 2
        or any(not isinstance(x, str) for x in hints)
    ):
        raise ValueError("hints — не более двух строк")
    if node["type"] == "project" and not node.get("project_path"):
        raise ValueError("Требуется project_path")
    if node["type"] == "code" and not node.get("project_path"):
        if not isinstance(node.get("starter"), str):
            raise ValueError("starter должен быть строкой")
        require_text(node, "solution")
        validate_check(node.get("check"))
    if node["type"] == "predict" and "expected" not in node:
        raise ValueError("Отсутствует expected")


def split_sections(day, path, raw):
    sections, ids = [], set()
    part = fence = None
    container = False
    def add(part, title):
        if part == "main":
            digest = hashlib.sha1(title.strip().lower().encode()).hexdigest()[:8]
            base = f"{day['id']}-t-{digest}"
        else:
            base = f"{day['id']}-{part}"
        sid, number = base, 2
        while sid in ids:
            sid, number = f"{base}-{number}", number + 1
        ids.add(sid)
        sections.append(dict(id=sid, part=part, title=title, file=path.name, raw=""))
    for line in raw.splitlines(True):
        if line.startswith(("~~~", "```")):
            fence = None if fence == line[:3] else fence or line[:3]
        if not fence and line.startswith("## "):
            title = line[3:].strip()
            lower = title.lower()
            container = lower.startswith("основной блок")
            if container:
                part = "main"
                continue
            part = next((value for prefix, value in (
                ("livecoding", "live"), ("повторение", "review"),
                ("закрепление", "final"), ("банк контроля", "bank")
            ) if lower.startswith(prefix)), "main")
            add(part, title)
        elif not fence and line.startswith("### ") and container:
            add("main", line[4:].strip())
        elif sections:
            sections[-1]["raw"] += line
    if not any(s["part"] == "live" for s in sections):
        sections.insert(0, dict(id=f"{day['id']}-live", part="live", title="Livecoding", file=path.name, raw=""))
    if not any(s["part"] == "review" for s in sections):
        sections.insert(1, dict(id=f"{day['id']}-review", part="review", title="Повторение и контроль", file=path.name, raw=""))
    return sections


def snapshot(trace=None, scope=""):
    course = read_yaml(COURSE / "course.yaml")
    days, tasks, ids, slots = [], {}, set(), {}
    skills = {}
    if course["schema"] != 1:
        raise ValueError("Ожидается schema: 1")
    for skill in course["skills"]:
        profile = skill["profile"]
        if (
            skill["id"] in skills
            or type(skill["revision"]) is not int
            or skill["revision"] < 1
            or not isinstance(profile, dict)
            or not profile
        ):
            raise ValueError("Некорректный профиль навыка")
        for kind, line in profile.items():
            if (
                not isinstance(line, dict)
                or kind not in TASK_TYPES | {"project"}
                or type(line.get("weight")) is not int
                or line["weight"] < 0
                or type(line.get("k")) is not int
                or line["k"] < 1
                or type(line.get("h")) is not int
                or line["h"] < 1
                or line["h"] > line["k"]
            ):
                raise ValueError(f"{skill['id']} — некорректный вес или порог h")
        if sum(line["weight"] for line in profile.values()) != 100:
            raise ValueError(f"{skill['id']} — сумма весов должна быть 100")
        if (
            sum(
                v["weight"]
                for name, v in profile.items()
                if name in {"single", "multi"}
            )
            > 15
        ):
            raise ValueError("Вес вариантов выше 15")
        if not any(
            k in {"code", "project", "written", "review"} and v["weight"]
            for k, v in profile.items()
        ):
            raise ValueError("Нужна открытая проверка навыка")
        if (
            skill.get("programming")
            and sum(v["weight"] for k, v in profile.items() if k in {"code", "project"})
            < 40
        ):
            raise ValueError("Для программирования нужны 40 баллов на code и project")
        skills[skill["id"]] = skill

    def register(value):
        if (
            not isinstance(value, str)
            or not re.fullmatch(r"[a-z0-9_-]{1,64}", value)
            or value in ids
        ):
            raise ValueError(f"Недопустимый или повторный ID {value!r}")
        ids.add(value)

    families = {}

    def add_task(node, folder):
        if "project" in node:
            raise ValueError("Используйте project_path")
        if node["type"] not in TASK_TYPES or node["skill"] not in skills:
            raise ValueError("Неподдерживаемый тип задания или неизвестный навык")
        validate_task(node)
        if "rubric" in node and node["type"] in {"written", "review", "oral"}:
            criteria.validate(node["type"], node["rubric"])
        if families.setdefault(node["family"], node["skill"]) != node["skill"]:
            raise ValueError("Одно семейство должно соответствовать одному навыку")
        if "example_result" in node:
            require_text(node, "example_result")
        if node.get("project_path"):
            projects.load_task(node, folder)
            criteria.validate(node["type"], node["project"]["checks"])
        if node["type"] in {"single", "multi"}:
            options = [require_text(opt, "id") for opt in node["options"]]
            correct = node["correct"]
            for opt in node["options"]:
                require_text(opt, "text")
            if (
                not isinstance(correct, list)
                or len(options) < 3
                or len(set(options)) != len(options)
                or not set(correct) < set(options)
                or len(set(correct)) != len(correct)
                or not correct
                or (node["type"] == "multi" and len(correct) < 2)
                or (node["type"] == "single" and len(correct) != 1)
            ):
                raise ValueError("Некорректные варианты или ключ ответа")
        tasks[node["id"]] = node

    locations = {}
    for path in sorted([*COURSE.glob("day-*.md"),*COURSE.glob("*/chapter.yaml"), *COURSE.glob("*/index.md")]):
        location = path.name if path.parent == COURSE else path.parent.name
        if scope and scope != location:
            continue
        projects.local(COURSE, path.relative_to(COURSE).as_posix())
        front = None
        if path.suffix == ".md":
            if (path.parent / "chapter.yaml").exists():
                raise ValueError(
                    f"{path.parent.name} — оставьте либо index.md, либо chapter.yaml"
                )
            match = re.match(
                r"^---[ \t]*\n([\s\S]*?)\n---[ \t]*(?:\n|$)",
                path.read_text("utf-8-sig"),
            )
            if not match:
                raise ValueError("index.md требует заголовок YAML между ---")
            day = yaml.safe_load(match[1])
            if "skills" in day:
                if not isinstance(day["skills"],list) or not set(day["skills"]) <= skills.keys():
                    raise ValueError("Проверьте skills занятия")
                day["sections"] = split_sections(day,path, path.read_text("utf-8-sig")[match.end():])
            else:
                section = day.pop("section",dict(id=day["id"]+"-main",title=day["title"]))
                day["sections"] = [dict(section,file="index.md")]
                front = match.end()
        else:
            day = read_yaml(path)
        if trace is not None:
            trace["days"][day["id"]] = location
        require_text(day, "title")
        if not day["sections"]:
            raise ValueError("Нужен раздел")
        for bank in sorted((path.parent / "bank").glob("*.yaml")):
            try:
                items = read_yaml(
                    projects.local(
                        path.parent, bank.relative_to(path.parent).as_posix()
                    )
                )
                if not isinstance(items, list):
                    raise ValueError("Ожидается список заданий")
                for node in items:
                    register(node["id"])
                    add_task(node, path.parent)
                    if trace is not None:
                        trace["tasks"][node["id"]] = [
                            day["id"],
                            bank.relative_to(COURSE).as_posix(),
                        ]
            except (ValueError, TypeError, KeyError, yaml.YAMLError) as exc:
                raise ValueError(f"{bank.name} — {exc}") from exc
        register(day["id"])
        for section in day["sections"]:
            register(section["id"])
            require_text(section, "title")
            try:
                source = projects.local(path.parent, section["file"]).resolve()
            except (OSError, ValueError) as exc:
                raise ValueError(
                    f"{path.parent.name}/{path.name} — {section['id']} — {exc}"
                ) from exc
            if not source.is_relative_to(path.parent.resolve()):
                raise ValueError("Недопустимый путь")
            raw = section.pop("raw") if "raw" in section else source.read_text(encoding="utf-8-sig")[front or 0 :]
            section["blocks"] = blocks = []
            offset = 0
            matches = list(re.finditer(r"(?m)^(~~~|```)ml[ \t]*$", raw))
            for match in re.finditer(
                r"(?m)^(~~~|```)ml[ \t]*\n([\s\S]*?)^\1[ \t]*$", raw
            ):
                if raw[offset : match.start()].strip():
                    blocks.append(
                        {
                            "kind": "text",
                            "html": markdown.render(raw[offset : match.start()]),
                        }
                    )
                offset = match.end()
                try:
                    node = yaml.safe_load(match[2])
                    if node.get("kind")=="lab":
                        node.setdefault("id",section["id"]+"-lab-"+str(len(blocks)))
                    register(node["id"])
                    locations[node["id"]] = (
                        f"{source.name}, строка {raw.count(chr(10), 0, match.start()) + 1}"
                    )
                    kind = node["kind"]
                    if kind == "task":
                        for k,v in dict(pool="practice",revision=1,family=node["id"],difficulty=1).items():
                            node.setdefault(k,v)
                        if section.get("part")=="bank" and node["pool"]!="control":
                            raise ValueError("В банке допустим только pool: control")
                        if section.get("part") and node["pool"]=="practice":
                            slot = dict(kind="slot",id="s-"+node["id"],quota=1,minutes=1,
                                fixed=node["id"],**{k:node[k] for k in ("pool","skill","type","difficulty")})
                            blocks.append(slot)
                            slots[slot["id"]]=slot
                        add_task(node, path.parent)
                        if trace is not None:
                            trace["tasks"][node["id"]] = [
                                day["id"],
                                source.relative_to(COURSE.resolve()).as_posix()
                                + ":"
                                + str(raw.count(chr(10), 0, match.start()) + 1),
                            ]
                    elif kind == "lab":
                        if node["lab"] not in ("compose","volume","airflow","mlflow","http"):
                            raise ValueError("Неизвестный стенд")
                        blocks.append(node)
                    elif kind == "slot":
                        if (
                            node["skill"] not in skills
                            or type(node["quota"]) is not int
                            or node["quota"] < 1
                        ):
                            raise ValueError("Неизвестный навык или неверная норма")
                        validate_selector(node)
                        blocks.append(node)
                        slots[node["id"]] = node
                    elif kind in {"text", "code", "fold"}:
                        node["html"] = (
                            markdown.render(node.get("body", ""))
                            if kind != "code"
                            else ""
                        )
                        blocks.append(node)
                    elif kind in {
                        "image",
                        "sequence",
                        "media",
                        "link",
                        "compare",
                        "variants",
                    }:
                        if kind == "sequence" and not node["frames"]:
                            raise ValueError("Нет кадров")
                        blocks.append(extras.media_block(node, path.parent))
                    else:
                        raise ValueError(f"Тип блока {kind} ещё не поддерживается")
                except (
                    ValueError,
                    KeyError,
                    TypeError,
                    AttributeError,
                    yaml.YAMLError,
                ) as exc:
                    raise ValueError(
                        f"{source.name}, строка {raw.count(chr(10), 0, match.start()) + 1} — {exc}"
                    ) from exc
            if any(m.start() >= offset for m in matches):
                raise ValueError(f"{source.name} — незакрытый блок ml")
            if raw[offset:].strip():
                blocks.append({"kind": "text", "html": markdown.render(raw[offset:])})
            weights = [block.get("minutes", 0) for block in section["blocks"]]
            if any(type(minutes) is not int or minutes < 0 for minutes in weights):
                raise ValueError(
                    f"{source.name} — minutes должен быть неотрицательным целым"
                )
            section["minutes_total"] = sum(b.get("minutes",0) for b in blocks if b["kind"]=="slot") if section.get("part") else sum(weights)
        day["sections"] = [s for s in day["sections"] if s.get("part")!="bank"]
        declared_minutes = sum(s["minutes_total"] for s in day["sections"])
        if "skills" in day and "planned_minutes" in day:
            if type(day["planned_minutes"]) is not int or day["planned_minutes"] < 0:
                raise ValueError(f"{path.name} — planned_minutes должен быть неотрицательным целым")
        elif "skills" not in day and day.get("planned_minutes", declared_minutes) != declared_minutes:
            raise ValueError(
                f"{path.name} — planned_minutes расходится с суммой блоков"
            )
        days.append(day)
    domains = []
    if "domains" in course:
        raw_domains = course["domains"]
        if not isinstance(raw_domains, list):
            raise ValueError("domains должен быть списком")
        seen_domains = set()
        for node in raw_domains:
            if not isinstance(node, dict):
                raise ValueError("domain должен быть объектом")
            did = require_text(node, "id")
            title = require_text(node, "title")
            if did in seen_domains:
                raise ValueError(f"Повторный domain {did}")
            seen_domains.add(did)
            domains.append({"id": did, "title": title})

    roadmap = None
    if "roadmap" in course:
        raw = course["roadmap"]
        if not isinstance(raw, list):
            raise ValueError("roadmap должен быть списком")
        day_ids = {d["id"] for d in days}
        roadmap = []
        seen_chapters = set()
        for index, node in enumerate(raw, 1):
            if not isinstance(node, dict):
                raise ValueError(f"roadmap[{index}] должен быть объектом")
            chapter_id = require_text(node, "chapter_id")
            if chapter_id in seen_chapters:
                raise ValueError(f"Повторный chapter_id {chapter_id}")
            seen_chapters.add(chapter_id)
            if type(node.get("order")) is not int or node["order"] < 1:
                raise ValueError("roadmap.order должен быть положительным целым")
            title = require_text(node, "title")
            planned = node.get("planned_minutes", 0)
            if type(planned) is not int or planned < 0:
                raise ValueError(
                    "roadmap.planned_minutes должен быть неотрицательным целым"
                )
            topics = node.get("topics", [])
            if not isinstance(topics, list) or any(
                not isinstance(x, str) or not x.strip() for x in topics
            ):
                raise ValueError("roadmap.topics должен быть списком непустых строк")
            skills_list = node.get("skills", [])
            if not isinstance(skills_list, list) or any(
                not isinstance(x, str) or not x.strip() for x in skills_list
            ):
                raise ValueError("roadmap.skills должен быть списком строк")
            contributions = node.get("contributions", {})
            if not isinstance(contributions, dict):
                raise ValueError("roadmap.contributions должен быть объектом")
            clean_contributions = {}
            for dname, weight in contributions.items():
                if not isinstance(dname, str) or not dname:
                    raise ValueError("Некорректный домен в contributions")
                if type(weight) is not int or weight < 0:
                    raise ValueError(
                        "Вес contributions должен быть неотрицательным целым"
                    )
                clean_contributions[dname] = weight
            if domains and any(
                key not in {d["id"] for d in domains}
                for key in clean_contributions
            ):
                raise ValueError(f"{chapter_id} — неизвестный домен в contributions")
            if chapter_id in day_ids:
                for sid in skills_list:
                    if sid not in skills:
                        raise ValueError(
                            f"{chapter_id} — неизвестный навык {sid} в roadmap.skills"
                        )
            roadmap.append(
                dict(
                    chapter_id=chapter_id,
                    order=node["order"],
                    title=title,
                    planned_minutes=planned,
                    topics=topics,
                    skills=skills_list,
                    contributions=clean_contributions,
                )
            )
        if domains:
            sums = {d["id"]: 0 for d in domains}
            for item in roadmap:
                for did, weight in item["contributions"].items():
                    if did in sums:
                        sums[did] += weight
            for did, total in sums.items():
                if total != 100:
                    raise ValueError(
                        f"Сумма contributions для домена {did} должна быть 100 (сейчас {total})"
                    )
    elements = {
        b["id"]: b
        for d in days
        for s in d["sections"]
        for b in s["blocks"]
        if "id" in b
    }
    checked = set()

    def verify(eid, stack):
        if eid in stack:
            raise ValueError(f"Цикл вложений — {eid}")
        if eid in checked:
            return
        b = elements[eid]
        refs = {
            "link": [b.get("target")],
            "compare": [b.get("left"), b.get("right")],
            "variants": b.get("items"),
        }.get(b["kind"], [])
        if b["kind"] == "fold" and b.get("target") and b["target"] not in elements:
            raise ValueError("Неизвестное вложенное пояснение")
        if b["kind"] == "variants" and not refs:
            raise ValueError("Нужны варианты")
        if b["kind"] == "sequence":
            for frame in b["frames"]:
                if not frame.get("src") and not frame.get("body"):
                    raise ValueError("Кадр требует src или body")
                if frame.get("code_id"):
                    target = elements.get(frame["code_id"])
                    if (
                        not target
                        or target["kind"] != "code"
                        or any(
                            type(n) != int
                            or not 1 <= n <= len(target["body"].splitlines())
                            for n in frame.get("lines", [])
                        )
                    ):
                        raise ValueError("Проверьте ссылку кадра на строки кода")
        for dest in refs:
            if dest not in elements:
                raise ValueError(f"{eid} — неизвестная ссылка {dest}")
            if b["kind"] != "link":
                verify(dest, stack | {eid})
        checked.add(eid)

    for eid in elements:
        try:
            verify(eid, set())
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"{locations[eid]} — {exc}") from exc
    json.dumps([days, tasks, skills], allow_nan=False)
    if not days:
        raise ValueError("Нет файлов занятий")
    if len({day["order"] for day in days}) != len(days):
        raise ValueError("Номера дней совпадают")
    return {
        "course_id": course["id"],
        "title": course["title"],
        "days": sorted(days, key=lambda day: day["order"]),
        "tasks": tasks,
        "slots": slots,
        "skills": skills,
        "domains": domains,
        "roadmap": roadmap,
    }


_course_cache = {}

def cached(conn):
    if DB in _course_cache:
        return _course_cache[DB]
    row = conn.execute("SELECT payload FROM cache WHERE id=1").fetchone()
    if row:
        saved = json.loads(row[0])
        old_ids = any(
            re.fullmatch(re.escape(day["id"]) + r"-(live|review|main|final)-[0-9]+", section["id"])
            for day in saved["days"] if "skills" in day for section in day["sections"]
        )
        if not old_ids and "domains" in saved and "roadmap" in saved:
            _course_cache[DB] = saved
            return saved
    try:
        data = snapshot()
        if not conn.execute("PRAGMA query_only").fetchone()[0]:
            save(conn, data)
        _course_cache[DB] = data
        return data
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        yaml.YAMLError,
    ) as exc:
        raise HTTPException(422, str(exc)) from exc


def save(conn, data):
    import hashlib

    _course_cache.clear()
    payload = json.dumps(data, ensure_ascii=False)
    conn.execute(
        "INSERT OR IGNORE INTO archived_courses VALUES (?,?)",
        (hashlib.sha256(payload.encode()).hexdigest(), payload),
    )
    conn.execute(
        "INSERT OR REPLACE INTO cache VALUES (1, ?)",
        (payload,),
    )



def candidates(data, slot):
    if slot.get("fixed"):
        return [data["tasks"][slot["fixed"]]]
    return [
        task
        for task in data["tasks"].values()
        if all(
            task.get(field) == slot.get(field)
            for field in ("skill", "type", "pool", "difficulty")
        )
        and task["pool"] == "practice"
    ]


def assign_tasks(conn, data, slot):
    slot_id = slot["id"]
    pool = review.ordered(conn, candidates(data, slot), slot_id)
    regular = [
        r[0]
        for r in conn.execute(
            "SELECT family FROM slot_assignments WHERE slot=? ORDER BY rowid",
            (slot_id,),
        )
    ]
    extra = [
        r[0]
        for r in conn.execute(
            "SELECT family FROM reserve WHERE slot=? ORDER BY rowid", (slot_id,)
        )
    ]
    by_family = {}
    for t in pool:
        by_family.setdefault(t["family"], t)
    occupied = variants.used_families(conn)
    seen = variants.seen(conn)
    tasks = []
    for family in regular + extra:
        if (
            family in regular
            and sum(task["family"] in regular for task in tasks) >= slot["quota"]
        ):
            continue
        row = conn.execute(
            "SELECT variant,item FROM practice_issues WHERE family=? AND active=1",
            (family,),
        ).fetchone()
        if row:
            t = data["tasks"].get(row[0])
            if (
                not t
                or t["family"] != family
                or t["pool"] != "practice"
                or t["skill"] != slot["skill"]
                or t["type"] != slot["type"]
            ):
                continue
            if row[1] != task_key(t):
                variants.issue(conn, slot_id, t, "revision")
        else:
            t = by_family.get(family)
            if not t:
                continue
            variants.issue(conn, slot_id, t, "initial")
        tasks.append(t)
    needed = slot["quota"] - sum(t["family"] in regular for t in tasks)
    for t in pool:
        if needed <= 0:
            break
        sig = variants.fingerprint(t)
        if t["family"] in occupied or sig in seen:
            continue
        conn.execute("INSERT INTO slot_assignments VALUES(?,?)", (slot_id, t["family"]))
        variants.issue(conn, slot_id, t, "initial")
        occupied.add(t["family"])
        seen.add(sig)
        tasks.append(t)
        needed -= 1
    return tasks


def prepare_day(conn, data, day):
    plans.remember(conn, day)
    for section in day["sections"]:
        for block in section["blocks"]:
            if block["kind"] == "slot" and block["pool"] == "practice":
                assign_tasks(conn, data, block)


def assigned(issues, data, slot):
    """Render only persisted issues. Reading a course never draws from its bank."""
    result = []
    placed = 0
    for vid, item, regular in issues.get(slot["id"], ()):
        task = data["tasks"].get(vid)
        if (
            not task
            or task_key(task) != item
            or task["pool"] != "practice"
            or any(task[k] != slot[k] for k in ("skill", "type"))
        ):
            continue
        if regular:
            if placed >= slot["quota"]:
                continue
            placed += 1
        result.append(task)
    return result


def view(conn, data):
    seen, occupied = variants.seen(conn), variants.used_families(conn)
    ids = {v for v, in conn.execute("SELECT variant FROM practice_issues")}
    attempted = {i for i, in conn.execute("SELECT DISTINCT issue_id FROM attempts")}
    completed_by_family = defaultdict(set)
    for family, variant, item in conn.execute("""
        SELECT i.family,i.variant,i.item FROM practice_issues i JOIN progress p ON i.item=p.item
        WHERE p.done=1 AND COALESCE((SELECT factor FROM attempts WHERE item=i.item ORDER BY id LIMIT 1),1)>0"""):
        completed_by_family[family].add((variant,item))
    issues = defaultdict(list)
    active = {}
    for slot, vid, item, regular, iid, origin in conn.execute("""
        SELECT i.slot,i.variant,i.item,a.family IS NOT NULL,i.id,i.origin FROM practice_issues i
        LEFT JOIN slot_assignments a ON a.slot=i.slot AND a.family=i.family
        WHERE i.active=1 ORDER BY a.family IS NULL,a.rowid,i.id"""):
        issues[slot].append((vid,item,regular))
        active[item] = iid, origin
    seed = conn.execute("SELECT value FROM preferences WHERE name='bank_seed'").fetchone()[0]
    extra = review.virtual_slots(conn)
    credits = dict(
        conn.execute("SELECT slot,COUNT(*) FROM check_credits GROUP BY slot")
    )
    opened = plans.started(conn)
    rows = {
        r[0]: {"answer": r[1], "score": r[2], "done": bool(r[3])}
        for r in conn.execute("SELECT item, answer, score, done FROM progress")
    }
    days = []
    due = len(exam.draw(conn,data,exam.Plan(),0)) if any("skills" in d for d in data["days"]) else 0
    for source_day in data["days"]:
        day = {**source_day, "sections": [], "started": source_day["id"] in opened}
        done_minutes = minutes = 0
        for source_section in source_day["sections"]:
            section = {**source_section, "blocks": []}
            day["sections"].append(section)
            section_done = 0
            for source_block in source_section["blocks"] + extra.get(section["id"], []):
                previous_done = done_minutes
                block = dict(source_block)
                section["blocks"].append(block)
                weight = block.get("minutes",0) if block["kind"]=="slot" else 0
                minutes += weight
                if block["kind"] == "slot":
                    if block["pool"] != "practice":
                        block["tasks"] = []
                        block["completed"] = min(
                            credits.get(block["id"], 0), block["quota"]
                        )
                        done_minutes += weight * block["completed"] / block["quota"]
                        section_done += done_minutes - previous_done
                        continue
                    pool = assigned(issues, data, block)
                    completed = sum(any(v != t["id"] or k == task_key(t)
                        for v,k in completed_by_family[t["family"]]) for t in pool)
                    if block.get("fixed"):
                        def fixed_done(t):
                            st = rows.get(task_key(t), {})
                            if not st.get("done"):
                                return False
                            if t["type"] == "oral":
                                return True
                            if t["type"] in ("written", "review"):
                                return st.get("score") is None or st["score"] >= 0.6
                            return st.get("score") == 1
                        completed = sum(fixed_done(t) for t in pool)
                    block["remaining"] = len(
                        {
                            t["family"]
                            for t in candidates(data, block)
                            if t["family"] not in occupied
                            and variants.fingerprint(t) not in seen
                        }
                    )
                    block["completed"] = min(completed, block["quota"])
                    block["size"] = len({t["family"] for t in candidates(data, block)})
                    done_minutes += weight * min(completed / max(1, block["quota"]), 1)
                    block["tasks"] = []
                    for task in pool:
                        item = {
                            field: task[field]
                            for field in ("id", "type", "prompt", "revision")
                        }
                        item.update(
                            {
                                field: task[field]
                                for field in ("options", "starter")
                                if field in task
                            }
                        )
                        if "project" in task:
                            item["project"] = projects.public(task["project"])
                        issue_id, origin = active[task_key(task)]
                        item.update(
                            family=task["family"],
                            issue_id=issue_id,
                            origin=origin,
                            tags=task.get("tags", []),
                        )
                        if "options" in item:
                            import random

                            item["options"] = list(item["options"])
                            random.Random(review.seed(conn, str(issue_id), seed)).shuffle(
                                item["options"]
                            )
                        state = dict(rows.get(task_key(task), {}))
                        if origin == "repeat" and issue_id not in attempted:
                            state = {}
                        if state.get("score") is not None and state["score"] < 1:
                            example = next(
                                (
                                    str(b["body"]).strip()
                                    + "\n→ "
                                    + str(b["output"]).strip()
                                    for b in reversed(section["blocks"])
                                    if b.get("kind") == "code" and b.get("output")
                                ),
                                None,
                            )
                            item["mistake"] = variants.feedback(
                                task, json.loads(state["answer"]), example
                            )
                            item["variants_left"] = len(
                                variants.alternatives(conn, data, task, ids, seen)
                            )
                        state["status"] = (
                            "graded"
                            if state.get("score") is not None
                            else "pending_review"
                            if state.get("answer") is not None
                            else "not_started"
                        )
                        item["state"] = state
                        item["hints_count"] = len(task.get("hints", []))
                        item["skill"] = task["skill"]
                        if (
                            item["state"].get("done")
                            and item["state"].get("score") is not None
                        ):
                            item["feedback"] = task["explanation"]
                        if item["state"].get("done") and task["type"] in {
                            "oral",
                            "written",
                            "review",
                        }:
                            item["rubric"] = task["rubric"]
                            item["reference"] = task["reference"]
                        block["tasks"].append(item)
                else:
                    pass
                section_done += done_minutes - previous_done
            section["progress"] = (
                round(100 * section_done / section["minutes_total"], 1)
                if section["minutes_total"]
                else None
            )
        day["progress"] = round(100 * done_minutes / minutes, 1) if minutes else None
        day["minutes_total"] = minutes
        days.append(day)
    result = {"title": data["title"], "days": days,"due":due}
    if isinstance(conn, Connection):
        conn.rendered = result
    return result


@app.middleware("http")
async def local_requests(request: Request, call_next):
    from fastapi.responses import JSONResponse

    allowed = {"127.0.0.1", "localhost"}
    host = request.headers.get("host", "")
    origin = request.headers.get("origin")
    if host.split(":")[0] not in allowed or (origin and origin != f"http://{host}"):
        return JSONResponse(
            {"detail": "Доступен только локальный интерфейс"}, status_code=403
        )
    if request.method not in {"GET", "HEAD"} and not secrets.compare_digest(
        request.headers.get("x-mltrainer", "").encode(), SESSION_TOKEN.encode()
    ):
        return JSONResponse({"detail": "Запрос вне интерфейса"}, status_code=403)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; img-src 'self' data:; media-src 'self' data:; frame-src http://127.0.0.1:18765 http://127.0.0.1:18766; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    response.headers["Cache-Control"] = (
        "no-store"
        if request.url.path == "/" or request.url.path.startswith("/api/")
        else "no-cache"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/")
def home():
    html = (STATIC / "index.html").read_text("utf8")
    return HTMLResponse(html.replace("__SESSION__", SESSION_TOKEN))


@app.get("/api/course")
def course_data():
    with database(write=False) as conn:
        extras.available(conn)
        return view(conn, cached(conn))


@app.post("/api/day/open")
def open_day(section: str = ""):
    with database() as conn:
        extras.available(conn)
        data = cached(conn)
        day = plans.select_day(data, section)
        conn.execute("INSERT OR REPLACE INTO preferences VALUES('current_day',?)",(day["id"],))
        if day["id"] not in plans.started(conn):
            prepare_day(conn, data, day)
            plans.allocate(conn, data)
        return view(conn, data)


@app.post("/api/reload")
def reload_course():
    try:
        data = snapshot()
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        yaml.YAMLError,
    ) as exc:
        raise HTTPException(422, str(exc)) from exc
    with database() as conn:
        save(conn, data)
        opened = plans.started(conn)
        for day in data["days"]:
            if day["id"] in opened:
                prepare_day(conn, data, day)
        plans.allocate(conn, data)
        if exam.active(conn):
            return {"control_active": True}
        return view(conn, data)


class Submission(BaseModel):
    answer: str | list[str] = ""
    revision: int | None = None
    issue_id: int | None = None
    seconds: int | None = None


@app.post("/api/item/{item_id}")
def submit(item_id: str, submission: Submission):
    with database() as conn:
        extras.available(conn)
        data = cached(conn)
        guard(conn,data,item_id)
        task = data["tasks"].get(item_id)
        if task:
            if task["pool"] != "practice" or task["revision"] != submission.revision:
                raise HTTPException(
                    409, "Задание недоступно или изменилось. Обновите главу."
                )
            variants.require(conn, task, submission.issue_id)
            answer = submission.answer
            score = control.grade(task, answer)
            if task["type"] not in {"code", "project"}:
                study.record(
                    conn, data, task, answer, score, elapsed=submission.seconds
                )
            else:
                # Compatibility with Step 3's save command. Never overwrite an existing grade.
                entry = conn.execute(
                    "SELECT payload FROM notes WHERE item=?", (task_key(task),)
                ).fetchone()
                note = json.loads(entry[0]) if entry else {}
                note["draft"] = answer
                conn.execute(
                    "INSERT OR REPLACE INTO notes VALUES(?,?)",
                    (task_key(task), json.dumps(note, ensure_ascii=False)),
                )
                if conn.execute(
                    "SELECT 1 FROM progress WHERE item=? AND done=1", (task_key(task),)
                ).fetchone():
                    return view(conn, data)
            previous = conn.execute(
                "SELECT done FROM progress WHERE item=?", (task_key(task),)
            ).fetchone()
            done = int(
                task["type"] not in {"code", "project"}
                or bool(previous and previous[0])
            )
            conn.execute(
                "INSERT OR REPLACE INTO progress VALUES (?, ?, ?, ?)",
                (task_key(task), json.dumps(answer, ensure_ascii=False), score, done),
            )
        else:
            raise HTTPException(404,"Нет задания")
        return view(conn,data)


@app.post("/api/item/{item_id}/recheck-predict")
def recheck_predict(item_id: str):
    with database() as conn:
        extras.available(conn)
        data = cached(conn)
        guard(conn, data, item_id)
        task = data["tasks"].get(item_id)
        if not task or task["pool"] != "practice" or task["type"] != "predict":
            return {
                "ok": False,
                "strict_score": 0,
                "llm_score": 0,
                "kind": "wrong",
                "note": "Допроверка доступна только для практических заданий predict.",
                "fallback": True,
            }
        key = task_key(task)
        attempt = conn.execute(
            "SELECT id, answer, score FROM attempts WHERE item=? AND mode='practice' ORDER BY id DESC LIMIT 1",
            (key,),
        ).fetchone()
        if not attempt:
            return {
                "ok": False,
                "strict_score": 0,
                "llm_score": 0,
                "kind": "wrong",
                "note": "Сначала отправьте ответ на проверку.",
                "fallback": True,
            }
        strict_attempt_id, raw_answer, strict_score = attempt
        if strict_score != 0:
            return {
                "ok": True,
                "strict_score": strict_score,
                "llm_score": strict_score,
                "kind": "format",
                "note": "Ответ уже засчитан.",
                "fallback": False,
                "course": view(conn, data),
            }
        user_answer = json.loads(raw_answer)
        res = assistant_api.recheck_predict(conn, task, user_answer)
        entry = conn.execute("SELECT payload FROM notes WHERE item=?", (key,)).fetchone()
        note_payload = json.loads(entry[0]) if entry else {}
        note_payload["predict_recheck"] = {
            "strict_attempt_id": strict_attempt_id,
            "strict_score": 0,
            "llm_score": res["score"],
            "kind": res["kind"],
            "note": res["note"],
            "fallback": res["fallback"],
            "answer": user_answer,
        }
        conn.execute(
            "INSERT OR REPLACE INTO notes VALUES(?,?)",
            (key, json.dumps(note_payload, ensure_ascii=False)),
        )
        if res["score"] == 1 and not res["fallback"]:
            study.record(conn, data, task, user_answer, 1)
            conn.execute(
                "INSERT OR REPLACE INTO progress VALUES (?, ?, ?, ?)",
                (key, json.dumps(user_answer, ensure_ascii=False), 1, 1),
            )
        return {
            "ok": not res["fallback"],
            "strict_score": 0,
            "llm_score": res["score"],
            "kind": res["kind"],
            "note": res["note"],
            "fallback": res["fallback"],
            "course": view(conn, data),
        }


@app.post("/api/variants/{item_id}/{issue_id}/{action}")
def change_variant(item_id: str, issue_id: int, action: str):
    with database() as conn:
        extras.available(conn)
        data = cached(conn)
        t = data["tasks"].get(item_id)
        if not t or action not in ("shown", "next", "repeat"):
            raise HTTPException(404, "Неизвестный вариант или действие")
        variants.require(conn, t, issue_id)
        if action == "shown":
            variants.mark_shown(conn, issue_id)
            return {"ok": True}
        chosen = variants.advance(conn, data, t, issue_id, action == "repeat")
        return {"variant": chosen, "course": view(conn, data)}


@app.get("/api/errors")
def errors():
    with database(write=False) as conn:
        extras.available(conn)
        return [
            {"item": r[0], "time": r[1]}
            for r in conn.execute(
                "SELECT item, created_at FROM attempts WHERE score=0 AND pending=0 AND mode='practice' ORDER BY id DESC LIMIT 100"
            )
        ]


@app.get("/api/control")
def control_overview():
    with database(write=False) as conn:
        return exam.overview(conn, cached(conn))


def guard(conn,data,item):
    # Delayed control lives in the separate "Контроль" tab and no longer blocks lessons.
    return


def get_code_task(conn, item_id, revision, issue_id=None):
    data = cached(conn)
    guard(conn,data,item_id)
    task = data["tasks"].get(item_id)
    if (
        not task
        or task["type"] not in {"code", "project"}
        or task["pool"] != "practice"
        or task["revision"] != revision
    ):
        raise HTTPException(409, "Задание недоступно или изменилось.")
    if exam.active(conn):
        raise HTTPException(409, "Сначала завершите контроль.")
    variants.require(conn, task, issue_id)
    return data, task


class CodeSubmission(BaseModel):
    issue_id: int | None = None
    seconds: int | None = None
    rows: list[list[list[str | int | float | None]]] | None = None
    answer: str
    revision: int


@app.post("/api/code/{item_id}/check")
def check_code(item_id: str, submission: CodeSubmission):
    from .docker_runtime import run_isolated

    if not submission.answer.strip():
        raise HTTPException(422, "Введите код.")
    with database() as conn:
        extras.available(conn)
        _, task = get_code_task(conn, item_id, submission.revision, submission.issue_id)
    if "project" in task:
        verdict = projects.run(task["project"], submission.answer, submission.rows)
    else:
        verdict = run_isolated(submission.answer, task["check"])
    payload = json.dumps(submission.answer, ensure_ascii=False)
    score = verdict.get("score", int(verdict["result"] == "passed"))
    with database() as conn:
        data, current = get_code_task(
            conn, item_id, submission.revision, submission.issue_id
        )
        if current != task:
            raise HTTPException(409, "Задание изменилось во время проверки.")
        study.record(
            conn,
            data,
            task,
            submission.answer,
            score,
            verdict.get("critical", False),
            elapsed=submission.seconds,
            checks=criteria.project(task, verdict),
        )
        conn.execute(
            "INSERT OR REPLACE INTO progress VALUES (?, ?, ?, 1)",
            (task_key(task), payload, score),
        )
        return {"verdict": verdict, "course": view(conn, data)}


@app.post("/api/code/{item_id}/trial")
def trial(item_id: str, submission: CodeSubmission):
    with database() as conn:
        _, task = get_code_task(conn, item_id, submission.revision, submission.issue_id)
    return run_trial(task, submission.answer)


def run_trial(task, answer, local=False):
    if "project" in task:
        project = task["project"]
    else:
        assets, inputs = {}, {}
        task_id = task.get("id", "")
        data_root = (COURSE / "data").resolve()
        if task_id and re.fullmatch(r"[A-Za-z0-9._-]+", task_id):
            data_dir = COURSE / "data" / task_id
            if (
                data_dir.is_dir()
                and not data_dir.is_symlink()
                and data_dir.resolve().is_relative_to(data_root)
            ):
                for p in sorted(data_dir.iterdir()):
                    if (
                        p.is_file()
                        and not p.is_symlink()
                        and p.resolve().is_relative_to(data_root)
                    ):
                        key = str(len(inputs))
                        assets[key] = base64.b64encode(p.read_bytes()).decode()
                        inputs[p.name] = f"asset.{key}"
        project = dict(
            initial={"main.py": ""},
            assets=assets,
            stages=[dict(id="main", entry="main.py", inputs=inputs, outputs={})],
            checks=[dict(id="trial", points=100, kind="io", stage="main")],
            timeout=30,
            runtime="python",
            seed=0,
        )
    answer = answer if "project" in task else json.dumps({"main.py": answer})
    return projects.run(project, answer, trial=True, local=local)


@app.post("/api/cancel")
def cancel():
    from .docker_runtime import cancel

    return cancel()



extras.install(app, database, cached, view, snapshot, DB, STATIC, COURSE)
exam.install(app, database, cached, run_trial)
review.install(app, database, cached, view)
livecoding.install(app, database, run_trial, ROOT)
workshops.install(app, database)


@app.get("/api/day/{day_id}/report")
def report(day_id:str):
    with database(write=False) as conn:
        extras.available(conn)
        data = cached(conn)
        day = next((d for d in data["days"] if d["id"] == day_id),None)
        if not day:
            raise HTTPException(404,"Нет занятия")
        state = study.dashboard(conn,data)
        live = livecoding.summary(conn,livecoding.get_bank(ROOT/"livecoding/bank.yaml"),day_id)
        sections = {s["id"] for s in day["sections"]}
        seconds = sum(t["seconds"] for t in state["ticks"] if t["section"] in sections)
        out = ["# "+day["title"],f"Активное время — {seconds//60} мин {seconds%60} с",
               "## Livecoding",f'{live["plan"]["solved"]} из {len(live["plan"]["problem_ids"])}']
        weak = set()
        for p in live["problems"]:
            if p["id"] not in live["plan"]["problem_ids"]:
                continue
            label = ("с подсказкой" if p.get("used_help") else "самостоятельно") if p["status"]=="solved" else "не решено"
            if label!="самостоятельно" or p["attempts"]>1:
                weak.add(p["category"])
            out.append(f'- {p["title"]} — {label}, попыток {p["attempts"]}. {p["notes"]}')
        out.append("Требуют внимания — "+(", ".join(sorted(weak)) or "нет"))
        out.append("## Отложенный контроль")
        for skill,n,correct in conn.execute("""SELECT skill,count(*),sum(score=1) FROM attempts
            WHERE mode='control' AND exam_id IN (SELECT id FROM exam_runs WHERE day_id=?) GROUP BY skill""",(day_id,)):
            out.append(f"- {skill} — верно {correct or 0}/{n}")
        for s in day["sections"]:
            if s.get("part")=="live":
                continue
            slots = {b["id"] for b in s["blocks"] if b["kind"]=="slot"}
            keys = {
                item for item,slot in conn.execute("SELECT item,slot FROM practice_issues") if slot in slots}
            rows = [h for h in state["history"] if h["item"] in keys]
            done = len({h["item"] for h in rows if h["score"]==1 and not h["pending"]})
            out.append(f'## {s["title"]} · {done}/{len(slots)}')
            for h in rows:
                if h["score"]!=1 or h["factor"]<1:
                    out.append(f'- {h["prompt"]} — ответ {str(h["answer"])[:500]}, оценка {h["score"]}, помощь ×{h["factor"]}')
            for key in keys:
                note = state["notes"].get(key,{})
                if note.get("memo") or note.get("reason"):
                    out.append(f'- {key} — {note.get("memo","")} {note.get("reason","")}')
                for kind,q in conn.execute("SELECT kind,question FROM ai_calls WHERE context=? AND kind!='grade'",(key,)):
                    out.append(f"- Помощь ({kind}) — {q}")
        out.append("## Навыки · M / D / C")
        for name,v in state["domains"].items():
            out.append(f'- {name} — {v["m"]}% / {v["d"]}% / {v["c"]}%')
        cfg=live["settings"]
        out.append(f'## Ближайший контроль · пауза {cfg["control_delay_hours"]} ч')
        from datetime import timedelta
        used = variants.used_families(conn)
        for sid,stamp in control.last_practice(conn,data).items():
            if any(t["skill"]==sid and t["pool"]=="control" and t["family"] not in used for t in data["tasks"].values()):
                out.append(f'- {sid} — {(stamp+timedelta(hours=cfg["control_delay_hours"])).isoformat()}')
        return {"text":assistant_api.sanitized("\n\n".join(out))}
