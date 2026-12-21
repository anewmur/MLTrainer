"""Day plans and durable links between control responses and completion quotas."""

import json
from collections import Counter
from fastapi import HTTPException


def layout(day):
    return [
        dict(
            section=s["id"],
            **{
                k: b[k]
                for k in (
                    "id",
                    "kind",
                    "minutes",
                    "quota",
                    "pool",
                    "skill",
                    "type",
                    "difficulty",
                )
                if k in b
            },
        )
        for s in day["sections"]
        for b in s["blocks"]
        if b["kind"] == "slot" or b.get("minutes")
    ]


def remember(conn, day):
    conn.execute(
        "INSERT INTO day_plans(day,plan) VALUES(?,?) ON CONFLICT(day) DO UPDATE SET plan=excluded.plan",
        (day["id"], json.dumps(layout(day), ensure_ascii=False)),
    )


def migrate(conn):
    legacy = not conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='day_plans'"
    ).fetchone()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS day_plans(day TEXT PRIMARY KEY,plan TEXT NOT NULL,started TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS check_credits(session INTEGER PRIMARY KEY,slot TEXT NOT NULL)"
    )
    if "critical_checks" not in {
        r[1] for r in conn.execute("PRAGMA table_info(attempts)")
    }:
        conn.execute("ALTER TABLE attempts ADD COLUMN critical_checks TEXT")
    if not legacy:
        return
    cached = conn.execute("SELECT payload FROM cache WHERE id=1").fetchone()
    if not cached:
        return
    old = json.loads(cached[0])
    slots = {s for (s,) in conn.execute("SELECT DISTINCT slot FROM practice_issues")}
    done = {k for (k,) in conn.execute("SELECT item FROM progress WHERE done=1")}
    had_exam = conn.execute(
        "SELECT 1 FROM control_sessions WHERE status IN ('submitted','diagnostic') LIMIT 1"
    ).fetchone()
    for d in old["days"]:
        if any(
            b.get("id") in slots | done
            or (had_exam and b.get("pool") in ("control", "learn"))
            for sec in d["sections"]
            for b in sec["blocks"]
        ):
            remember(conn, d)
    allocate(conn, old)


def started(conn):
    return {
        d: json.loads(p)
        for d, p in conn.execute("SELECT day,plan FROM day_plans ORDER BY rowid")
    }


def allocate(conn, data=None):
    """Credit each nonempty response once, in opening order. Never move a saved credit."""
    plans = started(conn)
    if not plans:
        return
    if data is None:
        row = conn.execute("SELECT payload FROM cache WHERE id=1").fetchone()
        if not row:
            return
        data = json.loads(row[0])
    days = {d["id"] for d in data["days"]}
    groups = [
        b
        for day, blocks in plans.items()
        if day in days
        for b in blocks
        if b["kind"] == "slot" and b["pool"] != "practice"
    ]
    if not groups:
        return
    counts = Counter(slot for (slot,) in conn.execute("SELECT slot FROM check_credits"))
    skipped = {
        family
        for (family,) in conn.execute(
            "SELECT family FROM attempts WHERE mode='control' AND skipped=1"
        )
    }
    for frozen, results in conn.execute(
        "SELECT frozen,results FROM exam_runs WHERE mode='learn' AND status IN ('submitted','expired','training')"
    ):
        skipped.update(
            e["task"]["family"]
            for e, r in zip(json.loads(frozen), json.loads(results))
            if r["skipped"]
        )
    for sid, family, status, skill, kind, difficulty in conn.execute("""
        SELECT id,family,status,skill,json_extract(snapshot,'$.type'),json_extract(snapshot,'$.difficulty')
        FROM control_sessions WHERE status IN ('submitted','diagnostic')
        AND id NOT IN (SELECT session FROM check_credits) ORDER BY id"""):
        if family in skipped:
            continue
        for b in groups:
            if (b["pool"], b["skill"], b["type"], b["difficulty"]) != (
                "learn" if status == "diagnostic" else "control",
                skill,
                kind,
                difficulty,
            ):
                continue
            slot = b["id"]
            if counts[slot] < b["quota"]:
                conn.execute("INSERT INTO check_credits VALUES(?,?)", (sid, slot))
                counts[slot] += 1
                break


def select_day(data, section):
    if not section:
        return data["days"][0]
    for d in data["days"]:
        if any(s["id"] == section for s in d["sections"]):
            return d
    raise HTTPException(404, "Раздел не найден. Обновите главы.")
