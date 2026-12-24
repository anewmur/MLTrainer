"""Eligibility, grading and history."""

from datetime import datetime, timedelta, timezone
import json
import re

from fastapi import HTTPException
from . import variants


LOCAL_TYPES = {
    "single",
    "multi",
    "predict",
    "written",
    "review",
    "oral",
    "code",
    "project",
}
DELAY = timedelta(hours=72)


def utcnow():
    return datetime.now(timezone.utc)


def utc_date(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)



def _norm_predict(text):
    s = str(text).strip()
    s = re.sub(r"\s*([|,[\]():])\s*", r"\1", s)
    s = re.sub(r"\s+", " ", s)
    if re.search(r"[A-Za-zА-Яа-яЁё]", s):
        s = s.lower()
    return s

def grade(task, answer):
    if task["type"] in {"single", "multi"}:
        options = {o["id"] for o in task["options"]}
        if (
            not isinstance(answer, list)
            or not answer
            or not set(answer) <= options
            or len(answer) != len(set(answer))
            or (task["type"] == "multi" and len(answer) == len(options))
            or (task["type"] == "single" and len(answer) != 1)
        ):
            raise HTTPException(422, "Проверьте выбранные варианты")
        return int(set(answer) == set(task["correct"]))
    if not isinstance(answer, str) or not answer.strip():
        raise HTTPException(422, "Введите текстовый ответ")
    if task["type"] == "predict":
        rule = task.get("comparator", "exact")
        kind = rule.get("kind") if isinstance(rule, dict) else rule
        expected = task["expected"]
        try:
            if kind in {"float", "approx", "numeric"}:
                import math

                opts = rule if isinstance(rule, dict) else {}
                return int(
                    math.isclose(
                        float(answer),
                        float(expected),
                        abs_tol=opts.get("atol", 1e-8),
                        rel_tol=opts.get("rtol", 1e-5),
                    )
                )
            if kind in {"json", "structured"}:
                return int(json.loads(answer) == expected)
            if kind == "exception":
                return int(answer.split(":")[0].strip() == str(expected))
        except (ValueError, TypeError, OverflowError):
            return 0
        return int(_norm_predict(answer) == _norm_predict(expected))
    return None


def migrate(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS practice_clock (
            skill TEXT PRIMARY KEY, completed_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS control_sessions (
            id INTEGER PRIMARY KEY,
            family TEXT NOT NULL UNIQUE,
            skill TEXT NOT NULL,
            profile_revision INTEGER NOT NULL,
            snapshot TEXT NOT NULL,
            started_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open'
        );
        CREATE UNIQUE INDEX IF NOT EXISTS control_one_open
            ON control_sessions(status) WHERE status = 'open';
    """)
    # Serialize schema changes when two requests hit an old database together.
    conn.execute("BEGIN IMMEDIATE")
    columns = {row[1] for row in conn.execute("PRAGMA table_info(attempts)")}
    for name, declaration in {
        "mode": "TEXT NOT NULL DEFAULT 'practice'",
        "hints_used": "INTEGER",
        "skill": "TEXT",
        "family": "TEXT",
        "task_type": "TEXT",
        "profile_revision": "INTEGER",
    }.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE attempts ADD COLUMN {name} {declaration}")


def profiles(data):
    return data.get("skills", {})


def last_practice(conn, data):
    clocks = {
        skill: utc_date(at)
        for skill, at in conn.execute("SELECT skill, completed_at FROM practice_clock")
    }
    # Earlier archives timestamped only automatically checked answers.
    task_skills = {
        variants.task_key(task): task["skill"]
        for task in data["tasks"].values()
        if task["pool"] == "practice"
    }
    for item, at in conn.execute(
        "SELECT item, MAX(created_at) FROM attempts WHERE mode='practice' AND skill IS NULL GROUP BY item"
    ):
        skill = task_skills.get(item)
        stamp = utc_date(at)
        if skill and (skill not in clocks or stamp > clocks[skill]):
            clocks[skill] = stamp
    return clocks


def record_practice(conn, skill):
    stamp = utcnow().isoformat()
    conn.execute(
        """
        INSERT INTO practice_clock VALUES (?, ?)
        ON CONFLICT(skill) DO UPDATE SET completed_at=MAX(completed_at, excluded.completed_at)
    """,
        (skill, stamp),
    )


def eligible_tasks(conn, data, now, include_projects=False):
    seen = variants.used_families(conn)
    fingerprints = variants.seen(conn)
    clocks = last_practice(conn, data)
    delay = conn.execute("SELECT value FROM preferences WHERE name='control_delay_hours'").fetchone()
    wait = timedelta(hours=int(delay[0])) if delay else DELAY
    eligible, due = [], []
    for task in data["tasks"].values():
        if (
            task["pool"] != "control"
            or task["type"] not in LOCAL_TYPES
            or task["family"] in seen
            or variants.fingerprint(task) in fingerprints
        ):
            continue
        if "project" in task and not include_projects:
            continue
        skill = task["skill"]
        profile = profiles(data).get(skill, {}).get("profile", {})
        if task["type"] not in profile or skill not in clocks:
            continue
        ready_at = clocks[skill] + wait
        if ready_at <= now:
            eligible.append(task)
        else:
            due.append(ready_at)
    return sorted(eligible, key=lambda task: task["id"]), min(due, default=None)


def confirmation(conn, data):
    results = []
    for skill, profile in sorted(profiles(data).items()):
        rows = dict(
            conn.execute(
                """
            SELECT task_type, COUNT(DISTINCT family)
            FROM attempts WHERE mode='control' AND hints_used=0 AND pending=0 AND dispute IS NULL AND skipped=0
              AND skill=? AND profile_revision=?
            GROUP BY task_type
        """,
                (skill, profile["revision"]),
            )
        )
        value = sum(
            line["weight"] * min(rows.get(kind, 0) / line["h"], 1)
            for kind, line in profile["profile"].items()
        )
        results.append(
            {
                "skill": skill,
                "title": profile["title"],
                "c": round(value, 1),
                "counts": {kind: rows.get(kind, 0) for kind in profile["profile"]},
            }
        )
    return results


