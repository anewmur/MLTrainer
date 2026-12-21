"""A slot reserves families. Each family has one current assignment and an immutable issue history."""

import hashlib
import json
import unicodedata
from uuid import uuid4
from fastapi import HTTPException


def task_key(t):
    return f"{t['id']}@{t['revision']}"


def fingerprint(t):
    # Ignore option order, option ids and presentation-only differences.
    def norm(text):
        return " ".join(unicodedata.normalize("NFKC", text).casefold().split())

    body = [
        norm(t["prompt"]),
        t.get("starter", "").strip(),
        sorted(norm(o["text"]) for o in t.get("options", [])),
    ]
    return hashlib.sha256(json.dumps(body, ensure_ascii=False).encode()).hexdigest()


def migrate(conn):
    if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='practice_issues'"
    ).fetchone():
        return
    conn.execute("""CREATE TABLE practice_issues(
        id INTEGER PRIMARY KEY, slot TEXT NOT NULL, family TEXT NOT NULL, skill TEXT NOT NULL,
        variant TEXT NOT NULL, item TEXT NOT NULL, fingerprint TEXT NOT NULL,
        issued_at TEXT DEFAULT CURRENT_TIMESTAMP, shown_at TEXT, origin TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1)""")
    conn.execute(
        "CREATE UNIQUE INDEX one_active_issue ON practice_issues(family) WHERE active=1"
    )
    conn.execute("CREATE INDEX variant_lookup ON practice_issues(item,active)")
    conn.execute(
        "ALTER TABLE attempts ADD COLUMN issue_id INTEGER REFERENCES practice_issues(id)"
    )
    conn.execute(
        "INSERT OR IGNORE INTO preferences VALUES('profile_id',?)", (uuid4().hex,)
    )
    row = conn.execute("SELECT payload FROM cache WHERE id=1").fetchone()
    if not row:
        return
    # Reconstruct the ID from the old snapshot, before a new bank can change ordering.
    tasks = json.loads(row[0])["tasks"]
    for slot, family, old_id in conn.execute(
        "SELECT slot,family,NULL FROM slot_assignments UNION ALL SELECT slot,family,task FROM reserve"
    ).fetchall():
        pool = [
            t
            for t in tasks.values()
            if t["pool"] == "practice" and t["family"] == family
        ]
        if not pool:
            continue
        t = min(pool, key=lambda t: (t["id"] != old_id, t["id"]))
        issue_id = issue(conn, slot, t, "legacy")
        conn.execute(
            """UPDATE attempts SET issue_id=? WHERE item=? AND mode='practice'""",
            (issue_id, task_key(t)),
        )
        # The old app did not log when a task was displayed. Do not invent a timestamp.
        conn.execute(
            "UPDATE practice_issues SET issued_at=NULL WHERE id=?", (issue_id,)
        )
        if t["type"] in ("code", "project"):
            progress = conn.execute(
                "SELECT answer FROM progress WHERE item=? AND done=0 AND answer IS NOT NULL",
                (task_key(t),),
            ).fetchone()
            if progress:
                conn.execute(
                    "INSERT OR IGNORE INTO notes VALUES(?,?)",
                    (task_key(t), json.dumps({"draft": json.loads(progress[0])})),
                )


def issue(conn, slot, t, origin):
    conn.execute(
        "UPDATE practice_issues SET active=0 WHERE family=? AND active=1",
        (t["family"],),
    )
    issue_id = conn.execute(
        """INSERT INTO practice_issues(slot,family,skill,variant,item,fingerprint,origin)
              VALUES (?,?,?,?,?,?,?)""",
        (slot, t["family"], t["skill"], t["id"], task_key(t), fingerprint(t), origin),
    ).lastrowid
    from . import review

    if conn.execute("SELECT 1 FROM preferences WHERE name='bank_seed'").fetchone():
        conn.execute(
            "UPDATE practice_issues SET seed=? WHERE id=?",
            (review.seed(conn, str(issue_id)), issue_id),
        )
    return issue_id


def current(conn, t):
    return conn.execute(
        """SELECT id,slot,origin,shown_at FROM practice_issues
         WHERE item=? AND family=? AND active=1""",
        (task_key(t), t["family"]),
    ).fetchone()


def require(conn, t, issue_id=None):
    row = current(conn, t)
    if (
        not row
        or t["pool"] != "practice"
        or (issue_id is not None and row[0] != issue_id)
    ):
        raise HTTPException(
            409, "Этот вариант не выдан или уже заменён. Обновите страницу."
        )
    return row


def mark_shown(conn, issue_id):
    conn.execute(
        """UPDATE practice_issues SET shown_at=COALESCE(shown_at,CURRENT_TIMESTAMP)
                 WHERE id=? AND active=1""",
        (issue_id,),
    )


def seen(conn):
    return {
        r[0]
        for r in conn.execute(
            """SELECT fingerprint FROM practice_issues UNION SELECT fingerprint FROM author_seen"""
        )
    } | {
        fingerprint(json.loads(r[0]))
        for r in conn.execute("SELECT snapshot FROM control_sessions")
    }


def used_families(conn):
    return {
        r[0]
        for r in conn.execute("""SELECT family FROM slot_assignments
        UNION SELECT family FROM reserve UNION SELECT family FROM control_sessions
        UNION SELECT family FROM author_seen UNION SELECT family FROM practice_issues UNION SELECT family FROM attempts WHERE family IS NOT NULL""")
    }


def alternatives(conn, data, t, ids=None, seen_signatures=None):
    if ids is None:
        ids = {r[0] for r in conn.execute("SELECT variant FROM practice_issues")}
    signatures = set(seen_signatures) if seen_signatures is not None else seen(conn)
    options = []
    for other in sorted(
        data["tasks"].values(),
        key=lambda x: (abs(x["difficulty"] - t["difficulty"]), x["id"]),
    ):
        if (
            other["pool"] != "practice"
            or other["id"] in ids
            or any(t[field] != other[field] for field in ("skill", "family", "type"))
        ):
            continue
        sig = fingerprint(other)
        if sig not in signatures:
            options.append(other)
            signatures.add(sig)
    return options


def advance(conn, data, t, issue_id, repeat):
    active, slot, _, _ = require(conn, t, issue_id)
    row = conn.execute(
        "SELECT score,pending FROM attempts WHERE issue_id=? ORDER BY id DESC LIMIT 1",
        (active,),
    ).fetchone()
    if not row or row[1] or row[0] >= 1:
        raise HTTPException(409, "Для перехода нужна проверенная попытка с ошибкой.")
    fresh = alternatives(conn, data, t)
    if not fresh and not repeat:
        raise HTTPException(
            409, "Новых вариантов в этом семействе нет. Доступен явный повтор."
        )
    if repeat and fresh:
        raise HTTPException(409, "В банке есть новый вариант.")
    nxt = t if repeat else fresh[0]
    issue(conn, slot, nxt, "repeat" if repeat else "retry")
    if repeat:
        # Keep previous submissions and notes. Clear only the editing buffer.
        row = conn.execute(
            "SELECT payload FROM notes WHERE item=?", (task_key(t),)
        ).fetchone()
        if row:
            note = json.loads(row[0])
            note["draft"] = None
            conn.execute(
                "UPDATE notes SET payload=? WHERE item=?",
                (json.dumps(note, ensure_ascii=False), task_key(t)),
            )
    return nxt["id"]


def feedback(t, answer, example=None):
    kind = t["type"]
    if kind in {"single", "multi"}:

        def choices(ids):
            return " · ".join(o["text"] for o in t["options"] if o["id"] in ids)

        result = "Выбрано — " + choices(answer) + "."
        expected = "Верный ответ — " + choices(t["correct"]) + "."
        if kind == "multi":
            expected += (
                " Лишнее — "
                + (choices(set(answer) - set(t["correct"])) or "нет")
                + ". Пропущено — "
                + (choices(set(t["correct"]) - set(answer)) or "нет")
                + "."
            )
    elif kind == "predict":
        result = f"Твой прогноз — {answer}."
        expected = f"Ожидаемый вывод — {t['expected']}."
    elif kind in {"code", "project"}:
        result = "Решение прошло не все проверки."
        expected = "Проверь результат на примере из условия."
    else:
        result = "Ответ не полностью соответствует критериям."
        expected = t.get("reference", "")
    return dict(
        observed=result,
        reason=t["explanation"],
        expected=expected,
        example=t.get("example_result") or example or "",
    )
