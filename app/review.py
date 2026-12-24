"""Practice selection and review reminders, with no reads from the control pool."""

import random
from datetime import timedelta
from fastapi import HTTPException
from pydantic import BaseModel, Field
from . import variants, control, exam


INTERVALS = (1, 3, 7, 14, 30)


def seed(conn, context, number=None):
    if number is None:
        number = conn.execute("SELECT value FROM preferences WHERE name='bank_seed'").fetchone()[0]
    return random.Random(number + ":" + str(context)).getrandbits(52)


def ordered(conn, pool, context):
    # Shuffle families, keep the author's first variant as the initial example.
    families = sorted({t["family"] for t in pool})
    random.Random(seed(conn, context)).shuffle(families)
    rank = {family: i for i, family in enumerate(families)}
    return sorted(pool, key=lambda t: (rank[t["family"]], t["id"]))


def pool(conn, data, skill=None, kind=None, difficulty=0):
    used = variants.used_families(conn)
    seen = variants.seen(conn)
    items = []
    for t in data["tasks"].values():
        if (
            t["pool"] != "practice"
            or (skill and t["skill"] != skill)
            or (kind and t["type"] != kind)
            or (difficulty and t["difficulty"] != difficulty)
            or t["family"] in used
            or variants.fingerprint(t) in seen
        ):
            continue
        if not exam.usable(t) and not (
            t.get("project") and t["project"]["checks"][0]["kind"] == "sql"
        ):
            continue
        items.append(t)
    return items


def schedule(schedule_rows, sid, title, rows, history, notes, now):
    if not rows:
        return None
    manual = schedule_rows.get(sid)
    errors = [
        x
        for x in rows
        if (not x["pending"] and x["score"] < 1)
        or x["factor"] < 1
        or notes.get(x["item"], {}).get("unsure")
    ]
    anchor = errors[-1] if errors else rows[0]
    first = {}
    for x in rows:
        first.setdefault(x["family"], x)
    completed = sum(
        x["aid"] > anchor["aid"]
        and not x["pending"]
        and x["score"] == 1
        and x["factor"] == 1
        for x in first.values()
    )
    if completed >= len(INTERVALS):
        return None
    date = control.utc_date(anchor["at"]) + timedelta(days=INTERVALS[completed])
    if date.weekday() >= 5:
        date += timedelta(days=7 - date.weekday())
    other = len(
        {
            x["family"]
            for x in history
            if x["aid"] > anchor["aid"] and x["skill"] != sid and not x["pending"]
        }
    )
    early = bool(errors and not completed and other >= 3)
    disabled = bool(manual and manual[0])
    if manual and manual[1] and manual[2] == rows[-1]["aid"]:
        date = control.utc_date(manual[1])
        early = False
    return dict(
        skill=sid,
        title=title,
        date=date.isoformat(),
        disabled=disabled,
        early=early,
        stage=completed + 1,
        ready=not disabled and (now >= date or early),
    )


class Preference(BaseModel):
    days: int | None = Field(default=None, ge=0, le=365)
    disabled: bool = False


def virtual_slots(conn):
    slots = {}
    for slot, in conn.execute("SELECT DISTINCT slot FROM reserve WHERE instr(slot,':')>0"):
        sec, skill, kind, diff = slot.split(":", 3)
        slots.setdefault(sec, []).append(
        dict(
            kind="slot",
            id=slot,
            quota=0,
            minutes=0,
            skill=skill,
            type=kind,
            difficulty=int(diff),
            pool="practice",
            extra=True,
        )
        )
    return slots


def additional(conn, data, sid, kind=None, difficulty=0):
    # Continue unfinished review issues before reserving another family.
    for variant, slot in conn.execute(
        """SELECT variant,slot FROM practice_issues i
            WHERE i.skill=? AND i.active=1 AND i.origin='review'
            AND NOT EXISTS(SELECT 1 FROM attempts WHERE issue_id=i.id) ORDER BY i.id DESC""",
        (sid,),
    ):
        t = data["tasks"].get(variant)
        if (
            t
            and (not kind or t["type"] == kind)
            and (not difficulty or t["difficulty"] == difficulty)
        ):
            return variant
    candidates = pool(conn, data, sid, kind, difficulty)
    if not candidates:
        raise HTTPException(
            409,
            "Новых доступных семейств нет. Измени фильтры, пополни банк или открой прежнюю задачу для явного повтора.",
        )
    t = ordered(conn, candidates, "review:" + sid)[0]
    sections = [s for day in data["days"] for s in day["sections"]]
    section = next(
        (s for s in sections if any(b.get("skill") == sid for b in s["blocks"])),
        sections[0],
    )
    # A virtual slot has zero minutes and cannot complete an unfilled planned slot.
    slot = f"{section['id']}:{sid}:{t['type']}:{t['difficulty']}"
    conn.execute("INSERT INTO reserve VALUES (?,?,?)", (slot, t["family"], t["id"]))
    variants.issue(conn, slot, t, "review")
    return t["id"]


def install(app, database, cached, view):
    @app.post("/api/schedule/{sid}")
    def preference(sid: str, body: Preference):
        with database() as conn:
            if exam.active(conn):
                raise HTTPException(409)
            if sid not in cached(conn)["skills"]:
                raise HTTPException(404)
            target = (
                (control.utcnow() + timedelta(days=body.days)).isoformat()
                if body.days is not None
                else None
            )
            anchor = conn.execute(
                "SELECT MAX(id) FROM attempts WHERE skill=?", (sid,)
            ).fetchone()[0]
            conn.execute(
                "INSERT OR REPLACE INTO review_schedule VALUES(?,?,?,?)",
                (sid, int(body.disabled), target, anchor),
            )
            return {"ok": True}

    @app.post("/api/practice/{sid}")
    def practice(sid: str, kind: str = "", difficulty: int = 0):
        with database() as conn:
            if exam.active(conn):
                raise HTTPException(409)
            data = cached(conn)
            if sid not in data["skills"]:
                raise HTTPException(404)
            item = additional(conn, data, sid, kind, difficulty)
            return dict(item=item, course=view(conn, data))
