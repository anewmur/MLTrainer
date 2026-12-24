"""Independent algorithm practice."""
import inspect
import json
import random
import re
from datetime import date, datetime, timedelta, timezone
from typing import Literal

import yaml
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import docker_runtime
from .runner import validate_check


class Settings(BaseModel):
    daily_target: int = Field(default=5, ge=1, le=20, strict=True)
    difficulty_mix: Literal["mixed","easy","medium"] = "mixed"
    control_delay_hours: int = Field(default=72, ge=1, le=168)


class Draft(BaseModel):
    code: str
    notes: str = ""
    seconds: int = Field(default=0, ge=0)

class Start(Settings):
    day_id: str


def help_used(conn,pid):
    conn.execute("""INSERT INTO livecoding_progress(problem_id,used_help) VALUES(?,1)
        ON CONFLICT(problem_id) DO UPDATE SET used_help=1""",(pid,))


def _category_stats(conn, bank):
    """Per-category weakness score based on recorded progress."""
    stats = {}
    for p in bank.values():
        stats.setdefault(p["category"], {
            "attempted": 0,
            "attempts": 0,
            "helped": 0,
            "slow": 0,
            "seen": 0,
        })
    for pid, status, attempts, best, used in conn.execute(
        "SELECT problem_id,status,attempts,best_seconds,used_help "
        "FROM livecoding_progress"
    ):
        p = bank.get(pid)
        if not p:
            continue
        s = stats[p["category"]]
        s["seen"] += 1
        if status == "attempted":
            s["attempted"] += 1
        if attempts:
            s["attempts"] += attempts
        if used:
            s["helped"] += 1
        if best and best >= 900:
            s["slow"] += 1
    for s in stats.values():
        score = (
            s["attempted"] * 5
            + s["helped"] * 3
            + s["attempts"] * 1
            + s["slow"] * 2
        )
        if s["seen"] == 0:
            score += 2
        s["score"] = score
    return stats


def assign(conn, bank, day_id, cfg=None):
    row = conn.execute(
        "SELECT problem_ids,difficulty_mix FROM day_livecoding WHERE day_id=?",
        (day_id,),
    ).fetchone()
    if row and cfg:
        return
    if not row and not cfg:
        raise HTTPException(409, "Сначала начните занятие")
    ids, mix = (json.loads(row[0]), row[1]) if row else ([], cfg.difficulty_mix)

    progress = {}
    solved = set()
    for pid, status, attempts, best, used in conn.execute(
        "SELECT problem_id,status,attempts,best_seconds,used_help "
        "FROM livecoding_progress"
    ):
        progress[pid] = {
            "status": status,
            "attempts": attempts or 0,
            "best": best,
            "used": bool(used),
        }
        if status == "solved":
            solved.add(pid)

    stats = _category_stats(conn, bank)

    def eligible(p, difficulty):
        if mix != "mixed" and p["difficulty"] != mix:
            return False
        if difficulty and p["difficulty"] != difficulty:
            return False
        return True

    def is_hard_repeat(pid):
        pr = progress.get(pid)
        return bool(
            pr
            and pr["status"] == "solved"
            and (
                pr["used"]
                or pr["attempts"] >= 2
                or (pr["best"] is not None and pr["best"] >= 900)
            )
        )

    def hard_key(pid):
        pr = progress[pid]
        return (pr["used"], pr["attempts"], pr["best"] or 0)

    def cat_counts():
        cc = {}
        for pid in ids:
            if pid in bank:
                cat = bank[pid]["category"]
                cc[cat] = cc.get(cat, 0) + 1
        return cc

    def pick_unsolved(difficulty):
        candidates = [
            pid
            for pid, p in bank.items()
            if pid not in ids
            and pid not in solved
            and eligible(p, difficulty)
        ]
        if not candidates:
            return None
        cc = cat_counts()
        scored = []
        for pid in candidates:
            cat = bank[pid]["category"]
            # Penalize categories already used in the current plan
            # (10x per occurrence) so the day plan spans several topics
            # while weak categories keep priority.
            depth = min(cc.get(cat, 0), 10)
            w = stats[cat]["score"] * (10 ** (10 - depth))
            scored.append((w, pid))
        best = max(w for w, _ in scored)
        top = [pid for w, pid in scored if w == best]
        return random.choice(top)

    def pick_hard_repeat(difficulty):
        candidates = [
            pid
            for pid, p in bank.items()
            if pid not in ids
            and eligible(p, difficulty)
            and is_hard_repeat(pid)
        ]
        if not candidates:
            return None
        return max(candidates, key=hard_key)

    need = 1 if row else cfg.daily_target
    added = 0
    while added < need:
        if mix == "mixed":
            want = "medium" if (len(ids) % 2) else "easy"
            pick = pick_unsolved(want) or pick_unsolved(None)
            if pick is None:
                pick = pick_hard_repeat(want) or pick_hard_repeat(None)
        else:
            pick = pick_unsolved(None) or pick_hard_repeat(None)
        if pick is None:
            if row:
                raise HTTPException(409, "Нет новых задач этой сложности")
            break
        ids.append(pick)
        added += 1

    conn.execute(
        "INSERT OR REPLACE INTO day_livecoding VALUES(?,?,?)",
        (day_id, json.dumps(ids), mix),
    )


def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS livecoding_progress(
        problem_id TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'unsolved',
        attempts INTEGER NOT NULL DEFAULT 0, solved_at TEXT, solved_day TEXT,
        best_seconds INTEGER, last_code TEXT, notes TEXT)""")
    if "used_help" not in {r[1] for r in conn.execute("PRAGMA table_info(livecoding_progress)")}:
        conn.execute("ALTER TABLE livecoding_progress ADD COLUMN used_help INTEGER DEFAULT 0")
    conn.execute("""CREATE TABLE IF NOT EXISTS day_livecoding(
        day_id TEXT PRIMARY KEY, problem_ids TEXT NOT NULL, difficulty_mix TEXT NOT NULL)""")
    conn.execute("DROP TABLE IF EXISTS livecoding_daily")


def load_bank(path):
    bank = {}
    for p in yaml.safe_load(path.read_text("utf-8-sig")):
        pid = p["id"]
        if not re.fullmatch("[a-z0-9-]+", pid) or pid in bank:
            raise ValueError(f"Недопустимый или повторный id {pid}")
        if p["difficulty"] not in ("easy", "medium") or not all(
            isinstance(p[k], str) and p[k].strip() for k in
            ("category","prompt","title","starter","solution","time_complexity","space_complexity")
        ):
            raise ValueError(f"Проверьте поля задачи {pid}")
        validate_check(p["check"])
        bank[pid] = p
    return bank


_bank_cache = {}

def get_bank(path):
    stamp = path.stat().st_mtime_ns
    cached = _bank_cache.get(path)
    if cached and cached[0] == stamp:
        return cached[1]
    bank = load_bank(path)
    _bank_cache[path] = (stamp, bank)
    return bank

def summary(conn, bank, day_id=""):
    today = date.today()
    day = today.isoformat()
    row = conn.execute("SELECT value FROM preferences WHERE name='livecoding_cfg'").fetchone()
    custom = bool(row)
    cfg = Settings.model_validate_json(row[0].replace('"all"','"mixed"')) if row else Settings()
    problems = {}
    for pid, p in bank.items():
        public = {k:v for k,v in p.items() if k not in ("solution","check")}
        problems[pid] = dict(public, status="unsolved", attempts=0, best_seconds=None,
                             last_code=None, notes="", solved_day=None, used_help=False)
    for pid,status,n,seconds,code,note,d,used in conn.execute(
        "SELECT problem_id,status,attempts,best_seconds,last_code,notes,solved_day,used_help FROM livecoding_progress"
    ):
        if pid in problems:
            problems[pid].update(status=status, attempts=n, best_seconds=seconds,
                                 last_code=code, notes=note or "", solved_day=d, used_help=bool(used))
    row = conn.execute("SELECT problem_ids FROM day_livecoding WHERE day_id=?", (day_id,)).fetchone()
    plan = json.loads(row[0]) if row else []
    solved = [i for i in plan if problems.get(i,{}).get("status")=="solved"]


    def counts(items):
        n = sum(p["status"] == "solved" for p in items)
        return dict(total=len(items), solved=n, unsolved=len(items)-n,
                    clean=sum(p["status"]=="solved" and not p.get("used_help") for p in items),
                    helped=sum(p["status"]=="solved" and p.get("used_help",False) for p in items),
                    untouched=sum(p["status"]=="unsolved" for p in items),
                    errors=sum(p["status"] == "attempted" for p in items))

    def breakdown(key):
        return {name: counts([p for p in problems.values() if p[key] == name])
                for name in sorted({p[key] for p in problems.values()})}

    days = {p["solved_day"] for p in problems.values()}
    days.update(d for d, in conn.execute(
        "SELECT value FROM preferences WHERE name GLOB 'livecoding_day:*'"))
    cursor = today if day in days else today - timedelta(days=1)
    streak = 0
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return dict(custom=custom,settings=cfg.model_dump(), started=bool(row),plan=dict(day_id=day_id,problem_ids=plan,solved=len(solved)),
                stats=dict(**counts(problems.values()), by_category=breakdown("category"),
                           by_difficulty=breakdown("difficulty"), streak=streak),
                problems=list(problems.values()))


def save_draft(conn, pid, body):
    conn.execute("""INSERT INTO livecoding_progress(problem_id,last_code,notes) VALUES(?,?,?)
        ON CONFLICT(problem_id) DO UPDATE SET last_code=excluded.last_code, notes=excluded.notes""",
        (pid,body.code,body.notes))


def record(conn, pid, body, passed):
    save_draft(conn, pid, body)
    conn.execute("""UPDATE livecoding_progress SET attempts=attempts+1,
        status=CASE WHEN ? OR status='solved' THEN 'solved' ELSE 'attempted' END
        WHERE problem_id=?""", (passed,pid))
    if passed:
        now = datetime.now(timezone.utc)
        day = now.astimezone().date().isoformat()
        # A second success on a later day must not erase the previous day of practice.
        conn.execute("INSERT OR IGNORE INTO preferences VALUES(?,?)", ("livecoding_day:"+day,day))
        sec = body.seconds or None
        conn.execute("""UPDATE livecoding_progress SET solved_at=?, solved_day=?,
            best_seconds=CASE WHEN best_seconds IS NULL OR ? < best_seconds THEN ? ELSE best_seconds END
            WHERE problem_id=?""", (now.isoformat(),day,sec,sec,pid))


def install(app, database, run_trial, root):
    router = APIRouter(prefix="/api/livecoding")
    path = root / "livecoding" / "bank.yaml"
    def tasks():
        try:
            return get_bank(path)
        except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
            raise HTTPException(422, f"Ошибка livecoding/bank.yaml — {exc}") from exc

    def problem(pid):
        bank = tasks()
        if pid not in bank:
            raise HTTPException(404, "Нет такой задачи")
        return bank[pid]

    @router.get("")
    def overview(day_id: str=""):
        with database(write=False) as conn:
            return summary(conn, tasks(),day_id)

    @router.post("/settings")
    def settings(body: Settings):
        with database() as conn:
            conn.execute("INSERT OR REPLACE INTO preferences VALUES('livecoding_cfg',?)",
                         (body.model_dump_json(),))
            conn.execute("INSERT OR REPLACE INTO preferences VALUES('control_delay_hours',?)",(str(body.control_delay_hours),))
            return summary(conn,tasks())

    @router.post("/start")
    def start(body: Start):
        with database() as conn:
            assign(conn,tasks(),body.day_id,body)
            return summary(conn,tasks(),body.day_id)

    @router.post("/add")
    def add(day_id:str):
        with database() as conn:
            assign(conn,tasks(),day_id)
            return summary(conn,tasks(),day_id)

    @router.post("/{problem_id}/help")
    def hint(problem_id:str):
        problem(problem_id)
        with database() as conn:
            help_used(conn,problem_id)
        return {"ok":True}

    @router.post("/{problem_id}/draft")
    def draft(problem_id: str, body: Draft):
        problem(problem_id)
        with database() as conn:
            save_draft(conn, problem_id, body)
        return {"saved": True}

    @router.post("/{problem_id}/trial")
    def trial(problem_id: str, body: Draft):
        task = problem(problem_id)
        parameters = {}
        try:
            parameters = inspect.signature(run_trial).parameters
        except (TypeError, ValueError):
            pass
        if "local" in parameters:
            return run_trial(task, body.code, local=True)
        return run_trial(task, body.code)

    @router.post("/{problem_id}/check")
    def check(problem_id: str, body: Draft, day_id:str=""):
        verdict = docker_runtime.run_isolated(
            body.code, problem(problem_id)["check"], local=True
        )
        with database() as conn:
            record(conn, problem_id, body, verdict["result"] == "passed")
            return dict(verdict=verdict, progress=summary(conn, tasks(),day_id))

    @router.post("/{problem_id}/solution")
    def solution(problem_id: str):
        p = problem(problem_id)
        return {k:p[k] for k in ("solution","time_complexity","space_complexity")}

    @router.post("/{problem_id}/reset")
    def reset(problem_id: str,day_id:str=""):
        problem(problem_id)
        with database() as conn:
            conn.execute("""UPDATE livecoding_progress SET status='unsolved', used_help=0, attempts=0,
                solved_at=NULL, solved_day=NULL, best_seconds=NULL, last_code=NULL WHERE problem_id=?""",
                (problem_id,))
            return summary(conn, tasks(),day_id)

    app.include_router(router)
