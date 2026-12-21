"""Server-timed, frozen control sets and separate entry diagnostics."""

from datetime import timedelta
import json
import random
import secrets
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field
from . import control, projects, variants, criteria, plans


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS exam_runs(
        id INTEGER PRIMARY KEY, mode TEXT, seed INTEGER, started TEXT, deadline TEXT,
        status TEXT DEFAULT 'open', frozen TEXT, answers TEXT, results TEXT, ended TEXT)""")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS one_exam ON exam_runs(status) WHERE status='open'"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS review_schedule(skill TEXT PRIMARY KEY, disabled INTEGER, due TEXT, anchor INTEGER)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS study_timeline(event INTEGER PRIMARY KEY, snapshot TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS day_history(day TEXT, revision INTEGER, snapshot TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(day,revision))"
    )
    if "day_id" not in {r[1] for r in conn.execute("PRAGMA table_info(exam_runs)")} :
        conn.execute("ALTER TABLE exam_runs ADD COLUMN day_id TEXT")
    legacy = conn.execute("SELECT id,profile_revision,snapshot FROM control_sessions WHERE status='open'").fetchone()
    if legacy and not active(conn):
        sid, revision, raw = legacy
        conn.execute("UPDATE control_sessions SET status='reserved' WHERE id=?", (sid,))
        start_run(conn, Plan(), 0, control.utcnow(), [dict(task=json.loads(raw),profile=revision,sid=sid)])
    cols = {r[1] for r in conn.execute("PRAGMA table_info(attempts)")}
    for name, declaration in {
        "confidence": "TEXT",
        "skipped": "INTEGER DEFAULT 0",
        "elapsed": "INTEGER",
        "exam_id": "INTEGER",
        "subtype": "TEXT",
    }.items():
        if name not in cols:
            conn.execute(f"ALTER TABLE attempts ADD COLUMN {name} {declaration}")
    if "seed" not in {r[1] for r in conn.execute("PRAGMA table_info(practice_issues)")}:
        conn.execute("ALTER TABLE practice_issues ADD COLUMN seed INTEGER")
    conn.execute(
        "INSERT OR IGNORE INTO preferences VALUES('bank_seed',?)",
        (str(secrets.randbits(52)),),
    )


class Plan(BaseModel):
    mode: Literal["control", "learn"] = "control"
    count: int = Field(default=1, ge=1, le=100)
    minutes: int = Field(default=30, ge=1, le=360)
    skills: list[str] = []
    types: list[str] = []
    difficulty: int = Field(default=0, ge=0, le=3)


class Edit(BaseModel):
    index: int = Field(ge=0)
    answer: str | list[str] | None = None
    flag: bool = False
    cursor: int = Field(default=0, ge=0)
    seconds: int = Field(default=0, ge=0, le=21600)


def usable(t):
    if t["type"] not in ("code", "project"):
        return True
    from .docker_runtime import configured

    project = t.get("project", {})
    if project and project["checks"][0]["kind"] == "sql":
        return False  # Never let the client self-report a control grade.
    return configured(project.get("runtime", "python"))


def draw(conn, data, plan, seed):
    if plan.mode == "control":
        pool = control.eligible_tasks(
            conn, data, control.utcnow(), include_projects=True
        )[0]
    else:
        used = variants.used_families(conn)
        seen = variants.seen(conn)
        pool = [
            t
            for t in data["tasks"].values()
            if t["pool"] == "learn"
            and t["family"] not in used
            and variants.fingerprint(t) not in seen
        ]
    rng = random.Random(seed)
    pool = sorted(pool, key=lambda t: t["id"])
    rng.shuffle(pool)
    result = []
    families = set()
    signatures = set()
    for t in pool:
        sig = variants.fingerprint(t)
        if (
            t["family"] in families
            or sig in signatures
            or not usable(t)
            or (plan.skills and t["skill"] not in plan.skills)
            or (plan.types and t["type"] not in plan.types)
            or (plan.difficulty and t["difficulty"] != plan.difficulty)
        ):
            continue
        task = dict(t)
        if "options" in t:
            task["options"] = list(t["options"])
            rng.shuffle(task["options"])
        result.append(task)
        families.add(t["family"])
        signatures.add(sig)
    return result


def active(conn):
    row = conn.execute(
        "SELECT id,mode,started,deadline,frozen,answers FROM exam_runs WHERE status='open'"
    ).fetchone()
    if not row:
        return None
    rid, mode, started, deadline, frozen, answers = row
    body = json.loads(answers)
    questions = []
    for i, entry in enumerate(json.loads(frozen)):
        t = entry["task"]
        q = {k: t[k] for k in ("type", "prompt", "starter", "options") if k in t}
        if "project" in t:
            q["project"] = projects.public(t["project"])
        q.update(body["items"][i])
        questions.append(q)
    return dict(
        batch=True,
        id=rid,
        mode=mode,
        started_at=started,
        deadline=deadline,
        server_time=control.utcnow().isoformat(),
        questions=questions,
        cursor=body["cursor"],
    )


def overview(conn, data):
    session = active(conn)
    if session:
        return dict(session=session, available=0, next_at=None, skills=[], pending=[])
    ready, due = control.eligible_tasks(conn, data, control.utcnow(), include_projects=True)
    total = len({t["family"] for t in ready})
    ready = draw(conn, data, Plan(), 0)
    pending = [
        dict(aid=i, item=item.split("@")[0])
        for i, item in conn.execute(
            "SELECT id,item FROM attempts WHERE mode='control' AND pending=1 ORDER BY id"
        )
    ]
    return {
        "pending": pending,
        "session": None,
        "diagnostics": len(draw(conn, data, Plan(mode="learn"), 0)),
        "recent": recent(conn),
        "excluded": max(0, total - len(ready)),
        "available": len(set(t["family"] for t in ready)),
        "next_at": due.isoformat() if due else None,
        "skills": control.confirmation(conn, data),
    }


def begin(conn, data, plan):
    if active(conn):
        raise HTTPException(409, "Уже есть открытая работа.")
    seed = secrets.randbits(52)
    pool = draw(conn, data, plan, seed)
    if len(pool) < plan.count:
        raise HTTPException(
            409, f"Не хватает заданий — {plan.count - len(pool)}. Банк не изменён."
        )
    now = control.utcnow()
    entries = []
    for t in pool[: plan.count]:
        revision = data["skills"][t["skill"]]["revision"]
        sid = conn.execute(
            """INSERT INTO control_sessions(family,skill,profile_revision,snapshot,started_at,status)
            VALUES(?,?,?,?,?,'reserved')""",
            (t["family"], t["skill"], revision, dump(t), now.isoformat()),
        ).lastrowid
        entries.append(dict(task=t, profile=revision, sid=sid))
    start_run(conn, plan, seed, now, entries)
    conn.execute("UPDATE exam_runs SET day_id=(SELECT value FROM preferences WHERE name='current_day') WHERE status='open'")
    return active(conn)


def start_run(conn, plan, seed, now, entries):
    initial = dict(
        cursor=0,
        items=[dict(answer=None, flag=False, seconds=0) for _ in entries],
    )
    conn.execute(
        """INSERT INTO exam_runs(mode,seed,started,deadline,frozen,answers)
        VALUES(?,?,?,?,?,?)""",
        (
            plan.mode,
            seed,
            now.isoformat(),
            (now + timedelta(minutes=plan.minutes)).isoformat(),
            dump(entries),
            dump(initial),
        ),
    )


def load(conn, rid):
    row = conn.execute(
        "SELECT mode,started,deadline,frozen,answers FROM exam_runs WHERE id=? AND status='open'",
        (rid,),
    ).fetchone()
    if not row:
        raise HTTPException(409, "Работа уже закрыта. Откройте результаты.")
    return (*row[:3], json.loads(row[3]), json.loads(row[4]))


# A single launcher owns the profile. Reserve work while holding SQLite's
# short write transaction. No database connection survives the Docker call.
_grading = set()


def editable(rid):
    if rid in _grading:
        raise HTTPException(409, "Идёт проверка этой работы.")


def edit(conn, rid, req):
    editable(rid)
    mode, _, deadline, entries, body = load(conn, rid)
    if req.index >= len(entries) or req.cursor >= len(entries):
        raise HTTPException(409, "Состояние изменилось. Обновите страницу.")
    if control.utcnow() >= control.utc_date(deadline):
        raise HTTPException(409, "Время истекло")
    t = entries[req.index]["task"]
    if req.answer is not None and (
        isinstance(req.answer, list) != (t["type"] in ("multi", "single"))
    ):
        raise HTTPException(422, "Неверный формат ответа")
    body["items"][req.index] = dict(
        answer=req.answer, flag=req.flag, seconds=req.seconds
    )
    body["cursor"] = req.cursor
    conn.execute("UPDATE exam_runs SET answers=? WHERE id=?", (dump(body), rid))
    return {"saved": True}


def check_source(t, answer):
    if "project" in t:
        return projects.run(t["project"], answer)
    from .docker_runtime import run_isolated

    return run_isolated(answer, t["check"])


def evaluate(entries, body):
    outcomes = {}
    for entry, draft in zip(entries, body["items"]):
        task, answer = entry["task"], draft["answer"]
        if task["type"] not in {"code", "project"} or not answer or not answer.strip():
            continue
        try:
            result = check_source(task, answer)
            outcomes[entry["sid"]] = (
                result["score"]
                if "score" in result
                else int(result["result"] == "passed"),
                bool(result.get("critical")),
                criteria.project(task, result),
                "",
            )
        except (HTTPException, ValueError, TypeError, KeyError, OSError, TimeoutError):
            outcomes[entry["sid"]] = (None, False, {}, "Проверка среды не завершена.")
    return outcomes


def finish(conn, rid, action, *, received=None, outcomes=None):
    mode, start, deadline, entries, body = load(conn, rid)
    now = received or control.utcnow()
    expired = now >= control.utc_date(deadline)
    if expired:
        action = "expired"
    status = {
        "submit": "submitted",
        "expired": "expired",
        "leave": "training",
        "abandon": "abandoned",
    }[action]
    results = []
    for entry, draft in zip(entries, body["items"]):
        t = entry["task"]
        answer = draft["answer"]
        skipped = not answer or isinstance(answer, str) and not answer.strip()
        pending = False
        critical = False
        checks = {}
        error = ""
        if action == "abandon":
            conn.execute(
                "UPDATE control_sessions SET status='abandoned' WHERE id=?",
                (entry["sid"],),
            )
            continue
        if skipped:
            score = 0
        else:
            try:
                score = control.grade(t, answer)
            except HTTPException:
                score = 0
                error = "Недопустимый набор вариантов."
            if t["type"] in {"code", "project"}:
                if expired or action == "leave":
                    score = None
                else:
                    score, critical, checks, error = outcomes[entry["sid"]]
            pending = score is None
        record_mode = (
            "control"
            if mode == "control" and action != "leave"
            else "diagnostic"
            if mode == "learn"
            else "training"
        )
        conn.execute(
            "UPDATE control_sessions SET status=? WHERE id=?",
            ("submitted" if record_mode == "control" else record_mode, entry["sid"]),
        )
        if record_mode == "control":
            # Family and profile were frozen before any prompt was delivered.
            conn.execute(
                """INSERT INTO attempts(item,answer,score,mode,hints_used,skill,family,task_type,
             profile_revision,pending,critical,skipped,elapsed,exam_id,created_at,subtype,critical_checks)
             VALUES(?,?,?,'control',0,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    variants.task_key(t),
                    dump(answer),
                    score or 0,
                    t["skill"],
                    t["family"],
                    t["type"],
                    entry["profile"],
                    int(pending),
                    int(critical),
                    int(skipped),
                    draft["seconds"],
                    rid,
                    deadline if expired else now.isoformat(),
                    t.get("subtype"),
                    dump(checks) if checks else None,
                ),
            )
        explanation = error or t["explanation"]
        if (
            not skipped
            and score is not None
            and score < 1
            and t["type"] in ("single", "multi", "predict")
        ):
            why = variants.feedback(t, answer)
            explanation = " ".join(why.values())
        results.append(
            dict(
                prompt=t["prompt"],
                score=score,
                skipped=skipped,
                pending=pending,
                feedback=explanation,
                answer=answer,
                flag=draft["flag"],
                seconds=draft["seconds"],
            )
        )
    conn.execute(
        "UPDATE exam_runs SET status=?,ended=?,results=? WHERE id=?",
        (status, deadline if expired else now.isoformat(), dump(results), rid),
    )
    plans.allocate(conn)
    return dict(id=rid, status=status, mode=mode, results=results)


def expire(conn):
    row = conn.execute(
        "SELECT id,deadline FROM exam_runs WHERE status='open'"
    ).fetchone()
    if row and row[0] not in _grading and control.utcnow() >= control.utc_date(row[1]):
        finish(conn, row[0], "expired")
        return True
    return False


def recent(conn):
    runs = conn.execute("""SELECT id,mode,status,started,ended,results,seed
        FROM exam_runs WHERE status!='open' ORDER BY id DESC LIMIT 50""").fetchall()
    if not runs:
        return []
    grouped = {}
    marks = ",".join("?" for _ in runs)
    for rid,*fields in conn.execute(f"""SELECT exam_id,score,pending,dispute,review FROM attempts
            WHERE exam_id IN ({marks}) AND mode='control' ORDER BY id""", [r[0] for r in runs]):
        grouped.setdefault(rid, []).append(fields)

    def reviewed(rid, res):
        rows = json.loads(res)
        attempts = grouped.get(rid, [])
        if len(attempts) == len(rows):
            for row, (score, pending, dispute, review) in zip(rows, attempts):
                if review:
                    row.update(
                        pending=bool(pending or dispute),
                        score=score,
                        feedback=("Оценка оспорена. " if dispute else "")
                        + json.loads(review)["feedback"],
                    )
        return rows

    return [
        dict(
            id=i,
            mode=m,
            status=s,
            started=at,
            ended=end,
            results=reviewed(i, res),
            seed=seed,
        )
        for i, m, s, at, end, res, seed in runs
    ]


def install(app, database, cached, run_trial):
    @app.post("/api/exam/start")
    def start(plan: Plan):
        with database() as conn:
            return begin(conn, cached(conn), plan)

    @app.post("/api/exam/{rid}/draft")
    def save(rid: int, body: Edit):
        with database() as conn:
            return edit(conn, rid, body)

    @app.post("/api/exam/{rid}/trial")
    def trial(rid: int, body: Edit):
        with database() as conn:
            editable(rid)
            _, _, _, entries, _ = load(conn, rid)
            if body.index >= len(entries) or not isinstance(body.answer, str):
                raise HTTPException(422)
            task = entries[body.index]["task"]
            if task["type"] not in {"code", "project"}:
                raise HTTPException(422)
        return run_trial(task, body.answer)

    @app.post("/api/exam/{rid}/finish")
    def submit(rid: int, action: Literal["submit", "leave", "abandon"]):
        claimed = False
        try:
            with database() as conn:
                editable(rid)
                if action != "submit" and any("skills" in day for day in cached(conn)["days"]):
                    raise HTTPException(409, "Сдайте обязательный контроль.")
                _, _, deadline, entries, body = load(conn, rid)
                received = control.utcnow()
                if (
                    action != "submit"
                    or received >= control.utc_date(deadline)
                    or not any(
                        e["task"]["type"] in {"code", "project"} for e in entries
                    )
                ):
                    return finish(conn, rid, action, received=received)
                _grading.add(rid)
                claimed = True
            outcomes = evaluate(entries, body)
            with database() as conn:
                return finish(
                    conn, rid, action, received=received, outcomes=outcomes
                )
        finally:
            if claimed:
                _grading.discard(rid)
