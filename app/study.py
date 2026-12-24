"""Local study history, pending reviews and independent-sample statistics."""

from collections import defaultdict
import json

from . import criteria, control, variants, review as reminders


def migrate(conn):
    for statement in (
        "CREATE TABLE IF NOT EXISTS notes(item TEXT PRIMARY KEY, payload TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS helps(item TEXT PRIMARY KEY, factor REAL NOT NULL)",
        "CREATE TABLE IF NOT EXISTS ticks(id TEXT PRIMARY KEY, section TEXT, category TEXT, seconds INTEGER, day TEXT)",
        "CREATE TABLE IF NOT EXISTS preferences(name TEXT PRIMARY KEY,value TEXT)",
        "CREATE TABLE IF NOT EXISTS reserve(slot TEXT, family TEXT PRIMARY KEY, task TEXT)",
        "CREATE TABLE IF NOT EXISTS archived_courses(hash TEXT PRIMARY KEY, payload TEXT)",
    ):
        conn.execute(statement)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(attempts)")}
    for name, kind in {
        "critical": "INTEGER DEFAULT 0",
        "factor": "REAL DEFAULT 1",
        "pending": "INTEGER DEFAULT 0",
        "review": "TEXT",
        "dispute": "TEXT",
    }.items():
        if name not in cols:
            conn.execute(f"ALTER TABLE attempts ADD COLUMN {name} {kind}")


def assist(conn, key, factor):
    conn.execute(
        "INSERT INTO helps VALUES (?,?) ON CONFLICT(item) DO UPDATE SET factor=min(factor,excluded.factor)",
        (key, factor),
    )


def record(conn, data, task, answer, score, critical=False, elapsed=None, checks=None):
    key = variants.task_key(task)
    factor = conn.execute("SELECT factor FROM helps WHERE item=?", (key,)).fetchone()
    factor = factor[0] if factor else 1
    issue_id = variants.require(conn, task)[0]
    variants.mark_shown(conn, issue_id)
    control.record_practice(conn, task["skill"])
    memo = conn.execute("SELECT payload FROM notes WHERE item=?", (key,)).fetchone()
    confidence = json.loads(memo[0]).get("confidence") if memo else None
    aid = conn.execute(
        """INSERT INTO attempts(item,answer,score,skill,family,task_type,profile_revision,hints_used,factor,pending,critical,issue_id,elapsed,subtype,confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            key,
            json.dumps(answer, ensure_ascii=False),
            score or 0,
            task["skill"],
            task["family"],
            task["type"],
            data["skills"][task["skill"]]["revision"],
            int(factor < 1),
            factor,
            int(score is None),
            int(critical),
            issue_id,
            max(0, min(elapsed, 86400)) if elapsed is not None else None,
            task.get("subtype") or ("fix" if task.get("starter") else "blank")
            if task["type"] == "code"
            else None,
            confidence,
        ),
    ).lastrowid
    if checks:
        conn.execute(
            "UPDATE attempts SET critical_checks=? WHERE id=?",
            (json.dumps(checks), aid),
        )
    return aid


def corrected(row, score):
    if row.get("skipped"):
        return 0
    b = row["options"]
    p = (
        1 / b
        if row["type"] == "single"
        else 1 / (2**b - 2)
        if row["type"] == "multi"
        else 0
    )
    return row["factor"] * (score - p) / (1 - p)


def summarize(rows, profile, now):
    from statistics import median

    details = []
    m = upper = d = c = k = r = 0
    weak = []
    for kind, cfg in profile.items():
        weight, size, h = cfg["weight"], cfg["k"], cfg["h"]
        unique = {}
        for row in rows:
            if row["type"] == kind:
                unique.setdefault(row["family"], row)
        sample = list(unique.values())[-size:]
        controls = [
            row
            for row in unique.values()
            if row["mode"] == "control"
            and not row["pending"]
            and row["clean"]
            and not row.get("skipped")
        ][-h:]
        n = len(sample)
        coverage = weight * n / size
        lower = (
            weight
            * max(
                0,
                sum(
                    corrected(row, 0 if row["pending"] else row["score"])
                    for row in sample
                ),
            )
            / size
        )
        high = (
            weight
            * max(
                0,
                sum(
                    corrected(row, 1 if row["pending"] else row["score"])
                    for row in sample
                ),
            )
            / size
        )
        m += lower
        upper += high
        d += coverage
        c += weight * len(controls) / h
        k += weight * max(0, sum(corrected(row, row["score"]) for row in controls)) / h
        r += (
            weight
            * sum(
                2
                ** (
                    -max(0, (now - control.utc_date(row["at"])).total_seconds())
                    / 5184000
                )
                for row in controls
            )
            / h
        )
        if (
            weight
            and kind not in {"single", "multi"}
            and (not n or lower < 0.6 * coverage)
        ):
            weak.append(kind)
        times = [x["elapsed"] for x in sample if x.get("elapsed") is not None]
        details.append(
            dict(
                kind=kind,
                n=n,
                target=size,
                controls=len(controls),
                h=h,
                first=sum(
                    x["score"] == 1 and x["factor"] == 1 and not x["pending"]
                    for x in sample
                ),
                errors=sum(
                    x["score"] == 0 and not x["pending"] and not x.get("skipped")
                    for x in sample
                ),
                skipped=sum(bool(x.get("skipped")) for x in sample),
                after=sum(
                    x["type"] == kind
                    and x is not unique[x["family"]]
                    and x["score"] == 1
                    and not x["pending"]
                    for x in rows
                ),
                median=round(median(times) / 60, 1) if times else None,
                last=sample[-1].get("at") if n else None,
                missing=max(0, size - n),
                coverage=round(coverage, 1),
                subtypes={
                    st: sum(x.get("subtype") == st for x in sample)
                    for st in {y.get("subtype") for y in sample if y.get("subtype")}
                },
                terms=[
                    dict(
                        aid=x.get("aid"),
                        mode=x["mode"],
                        at=x.get("at"),
                        factor=x["factor"],
                        score=None if x["pending"] else x["score"],
                        contribution=round(weight * corrected(x, x["score"]) / size, 4)
                        if not x["pending"]
                        else None,
                    )
                    for x in sample
                ],
                partial=sum(0 < x["score"] < 1 and not x["pending"] for x in sample),
                helped=sum(x["factor"] < 1 for x in sample),
                repeats=sum(x["type"] == kind for x in rows) - len(unique),
                points=round(lower, 1),
                weight=weight,
                pending=sum(bool(x["pending"]) for x in sample),
            )
        )
    unresolved = criteria.outstanding(rows)
    if d == 0:
        status = "Нет данных"
    elif any(item["pending"] for item in details):
        status = "Есть ответы без оценки"
    elif d < 80:
        status = "Данных недостаточно"
    elif m >= 75 and (c < 70 or k < 0.75 * c or weak or unresolved):
        reasons = []
        if c < 70:
            reasons.append("C ниже 70")
        if c and k < 0.75 * c:
            reasons.append("K ниже 75")
        if weak:
            reasons.append("нужна практика по " + ", ".join(weak))
        if unresolved:
            reasons.append("есть критическая ошибка")
        status = "Требуется проверка · " + ", ".join(reasons)
    else:
        status = next(
            label
            for threshold, label in [
                (90, "Устойчивый"),
                (75, "Уверенный"),
                (60, "Типовые задачи"),
                (40, "Базовый"),
                (20, "Фрагментарный"),
                (0, "Начальный"),
            ]
            if m >= threshold
        )
    return dict(
        status=status,
        unresolved_critical=len(unresolved),
        m=round(m, 1),
        upper=round(upper, 1),
        d=round(d, 1),
        c=round(c, 1),
        k=round(100 * k / c, 1) if c else None,
        r=round(100 * r / c, 1) if c else None,
        details=details,
    )


def dashboard(conn, data):
    now = control.utcnow()
    tasks = {variants.task_key(t): t for t in data["tasks"].values()}
    missing = {
        key
        for (key,) in conn.execute(
            "SELECT DISTINCT item FROM attempts WHERE mode='practice'"
        )
    } - tasks.keys()
    if missing:
        for (payload,) in conn.execute(
            "SELECT payload FROM archived_courses ORDER BY rowid DESC"
        ):
            for t in json.loads(payload)["tasks"].values():
                ident = variants.task_key(t)
                if ident in missing:
                    tasks[ident] = t
                    missing.discard(ident)
            if not missing:
                break
    grouped = defaultdict(list)
    history = []
    control_tasks = {
        t["family"]: t
        for (raw,) in conn.execute(
            "SELECT snapshot FROM control_sessions WHERE status='submitted'"
        )
        for t in [json.loads(raw)]
    }
    for (
        aid,
        key,
        score,
        mode,
        at,
        factor,
        pending,
        revision,
        review,
        dispute,
        hints,
        answer,
        family,
        critical,
        issue_id,
        skipped,
        elapsed,
        subtype,
        confidence,
        checks,
    ) in conn.execute(
        """SELECT id,item,score,mode,created_at,factor,pending,profile_revision,review,dispute,hints_used,answer,family,critical,issue_id,skipped,elapsed,subtype,confidence,critical_checks
               FROM attempts ORDER BY id"""
    ):
        t = control_tasks.get(family) if mode == "control" else tasks.get(key)
        if not t:
            continue
        row = dict(
            critical=bool(critical),
            skipped=bool(skipped),
            elapsed=elapsed,
            subtype=subtype,
            confidence=confidence,
            aid=aid,
            issue_id=issue_id,
            item=key,
            score=score,
            at=at,
            mode=mode,
            factor=factor,
            clean=hints == 0,
            pending=bool(pending or dispute),
            review=json.loads(review) if review else None,
            dispute=dispute,
            type=t["type"],
            skill=t["skill"],
            family=t["family"],
            options=len(t.get("options", [])),
        )
        row["critical_checks"] = criteria.recover(
            t, row, json.loads(checks) if checks else {}
        )
        if mode == "practice":
            row.update(prompt=t["prompt"], answer=json.loads(answer))
            history.append({k: v for k, v in row.items() if k != "critical_checks"})
        if t["skill"] in data["skills"] and (
            revision is None or revision == data["skills"][t["skill"]]["revision"]
        ):
            grouped[t["skill"]].append(row)
    notes = {
        key: json.loads(payload)
        for key, payload in conn.execute("SELECT item,payload FROM notes")
    }
    stats = []
    schedules = {s: fields for s,*fields in conn.execute("SELECT skill,disabled,due,anchor FROM review_schedule")}
    due = []
    for sid, skill in data["skills"].items():
        rows = grouped[sid]
        stats.append(
            dict(id=sid, title=skill["title"], **summarize(rows, skill["profile"], now))
        )
        reminder = reminders.schedule(
            schedules, sid, skill["title"], rows, history, notes, now
        )
        if reminder:
            due.append(reminder)
    ticks = [
        dict(section=s, category=c, seconds=t, day=d)
        for s, c, t, d in conn.execute(
            "SELECT section,category,SUM(seconds),day FROM ticks GROUP BY section,category,day"
        )
    ]
    by_skill = {s["id"]: s for s in stats}

    def aggregate(blocks):
        groups = {
            b["id"]: b for b in blocks if b["kind"] == "slot" and b.get("minutes")
        }
        total = sum(b["minutes"] for b in groups.values())
        return {
            key: round(
                sum(by_skill[b["skill"]][key] * b["minutes"] for b in groups.values())
                / total,
                1,
            )
            if total
            else None
            for key in ["m", "c", "d"]
        }

    summary = {}
    for day in data["days"]:
        for section in day["sections"]:
            summary[section["id"]] = aggregate(section["blocks"])
        summary[day["id"]] = aggregate(
            b for sec in day["sections"] for b in sec["blocks"]
        )
    summary["__course__"] = aggregate(
        b for day in data["days"] for sec in day["sections"] for b in sec["blocks"]
    )
    bank = reminders.pool(conn, data)
    for s in stats:
        s["available"] = len({t["family"] for t in bank if t["skill"] == s["id"]})
    domains = {}
    for skill in stats:
        name = data["skills"][skill["id"]].get("domain","Другие навыки")
        domains.setdefault(name,[]).append(skill)
    tree = {name:dict(skills=[s["id"] for s in group], **{
        k:round(sum(s[k] for s in group)/len(group),1) for k in ("m","d","c")
    }) for name,group in domains.items()}
    for domain in data.get("domains") or []:
        tree.setdefault(
            domain["id"],
            dict(skills=[], m=0.0, d=0.0, c=0.0, k=None),
        )
    result = dict(
        domains=tree,
        timeline=[
            dict(at=at, event=event, values=json.loads(raw))
            for event, raw, at in conn.execute(
                "SELECT event,snapshot,at FROM study_timeline ORDER BY event DESC LIMIT 100"
            )
        ],
        completed_days=[
            dict(day=day, revision=v, at=at, values=json.loads(raw))
            for day, v, raw, at in conn.execute(
                "SELECT day,revision,snapshot,at FROM day_history"
            )
        ],
        issues=[
            dict(
                id=i,
                variant=v,
                skill=s,
                family=f,
                item=k,
                issued_at=issued,
                shown_at=shown,
                origin=o,
                active=bool(active),
            )
            for i, v, s, f, k, issued, shown, o, active in conn.execute(
                "SELECT id,variant,skill,family,item,issued_at,shown_at,origin,active FROM practice_issues ORDER BY id"
            )
        ],
        profile_id=conn.execute(
            "SELECT value FROM preferences WHERE name='profile_id'"
        ).fetchone()[0],
        summary=summary,
        stats=stats,
        history=history[::-1],
        notes=notes,
        ticks=ticks,
        due=sorted(due, key=lambda x: x["date"]),
    )
    roadmap, bars = roadmap_view(conn, data, result, grouped=grouped)
    result["roadmap"] = roadmap
    result["competency_bars"] = bars
    for bar in bars:
        dom = result["domains"].get(bar["domain"])
        if dom is not None:
            dom["m"] = bar["earned_total"]
            dom["d"] = bar["passed_total"]
            dom["c"] = bar["c"]
            dom["k"] = bar["k"]
            dom["earned_total"] = bar["earned_total"]
            dom["passed_total"] = bar["passed_total"]
    return result


def _day_task_keys(day, data):
    keys = set()
    if not day:
        return keys
    for section in day.get("sections", []):
        for block in section.get("blocks", []):
            if block.get("kind") == "task":
                task = data["tasks"].get(block.get("id"))
                if task:
                    keys.add(variants.task_key(task))
            elif block.get("kind") == "slot" and block.get("fixed"):
                task = data["tasks"].get(block.get("fixed"))
                if task:
                    keys.add(variants.task_key(task))
    return keys


def _task_done(task, progress):
    state = progress.get(variants.task_key(task))
    if not state or not state[1]:
        return False
    score = state[0]
    if task["type"] == "oral":
        return True
    if task["type"] in {"written", "review"}:
        return score is None or score >= 0.6
    return score == 1


def _day_status(conn, day, data, opened, progress, day_keys, task_by_key):
    if not day:
        return "soon"
    has_attempts = False
    if day_keys:
        marks = ",".join("?" for _ in day_keys)
        has_attempts = (
            conn.execute(
                f"SELECT 1 FROM attempts WHERE item IN ({marks}) LIMIT 1",
                tuple(day_keys),
            ).fetchone()
            is not None
        )
    if not has_attempts and day["id"] not in opened:
        return "not_started"
    tasks = [task_by_key[key] for key in day_keys if key in task_by_key]
    if tasks and all(_task_done(task, progress) for task in tasks):
        return "done"
    return "in_progress"


def _domain_day_metrics(day, domain, data, state, task_by_key, day_keys, now, grouped=None):
    relevant = [
        task_by_key[key]
        for key in day_keys
        if key in task_by_key
        and data["skills"].get(task_by_key[key]["skill"], {}).get("domain") == domain
    ]
    if not relevant:
        return 0.0, 0.0
    keys_by_skill = defaultdict(set)
    for task in relevant:
        keys_by_skill[task["skill"]].add(variants.task_key(task))
    total = 0
    p_sum = 0.0
    m_sum = 0.0
    for sid, keys in keys_by_skill.items():
        if grouped is not None:
            rows = [row for row in grouped.get(sid, ()) if row["item"] in keys]
        else:
            rows = [row for row in reversed(state.get("history", ())) if row["item"] in keys]
        summary = summarize(rows, data["skills"][sid]["profile"], now)
        count = len(keys)
        total += count
        p_sum += summary["d"] * count
        m_sum += summary["m"] * count
    return round(p_sum / total, 1), round(m_sum / total, 1)


def roadmap_view(conn, data, state, grouped=None):
    now = control.utcnow()
    from . import plans

    opened = plans.started(conn)
    progress = {
        item: (score, done)
        for item, score, done in conn.execute(
            "SELECT item,score,done FROM progress"
        )
    }
    task_by_key = {variants.task_key(task): task for task in data["tasks"].values()}
    day_by_id = {day["id"]: day for day in data["days"]}
    raw = data.get("roadmap")

    if not raw:
        roadmap = []
        for day in sorted(data["days"], key=lambda d: d["order"]):
            keys = _day_task_keys(day, data)
            roadmap.append(
                {
                    "chapter_id": day["id"],
                    "order": day["order"],
                    "title": day["title"],
                    "planned_minutes": day.get(
                        "planned_minutes", day.get("minutes_total", 0)
                    ),
                    "topics": day.get("topics", []),
                    "skills": day.get("skills", []),
                    "contributions": {},
                    "status": _day_status(
                        conn, day, data, opened, progress, keys, task_by_key
                    ),
                }
            )
        return roadmap, []

    domains = data.get("domains") or []
    domain_titles = {d["id"]: d["title"] for d in domains}
    domain_ids = [d["id"] for d in domains]
    if not domain_ids:
        domain_ids = sorted(
            {key for item in raw for key in item.get("contributions", {})}
        )
        domain_titles = {key: key for key in domain_ids}

    metrics = {}
    roadmap = []
    ordered_roadmap = sorted(raw, key=lambda x: x["order"])
    for item in ordered_roadmap:
        chapter_id = item["chapter_id"]
        day = day_by_id.get(chapter_id)
        keys = _day_task_keys(day, data) if day else set()
        status = _day_status(conn, day, data, opened, progress, keys, task_by_key)
        roadmap.append(
            {
                "chapter_id": chapter_id,
                "order": item["order"],
                "title": item["title"],
                "planned_minutes": item.get("planned_minutes", 0),
                "topics": item.get("topics", []),
                "skills": item.get("skills", []),
                "contributions": item.get("contributions", {}),
                "status": status,
            }
        )
        for domain in domain_ids:
            weight = item.get("contributions", {}).get(domain, 0)
            if status == "soon" or not day or weight == 0:
                p_pct = 0.0
                m_pct = 0.0
            else:
                p_pct, m_pct = _domain_day_metrics(
                    day, domain, data, state, task_by_key, keys, now, grouped=grouped
                )
            metrics[(chapter_id, domain)] = (p_pct, m_pct, weight, status)

    bars = []
    for domain in domain_ids:
        segments = []
        earned_total = 0.0
        passed_total = 0.0
        for item in ordered_roadmap:
            chapter_id = item["chapter_id"]
            p_pct, m_pct, weight, status = metrics[(chapter_id, domain)]
            if weight <= 0:
                continue
            passed_pct = weight * p_pct / 100.0
            earned_pct = weight * m_pct / 100.0
            passed_total += passed_pct
            earned_total += earned_pct
            segments.append(
                {
                    "chapter_id": chapter_id,
                    "order": item["order"],
                    "title": item["title"],
                    "status": status,
                    "weight": weight,
                    "p_pct": p_pct,
                    "m_pct": m_pct,
                    "passed_pct": round(passed_pct, 4),
                    "earned_pct": round(earned_pct, 4),
                }
            )
        group = [
            skill
            for skill in state["stats"]
            if data["skills"].get(skill["id"], {}).get("domain") == domain
        ]
        c_value = state.get("domains", {}).get(domain, {}).get("c", 0.0)
        if not group:
            c_value = 0.0
        num = 0.0
        den = 0.0
        for skill in group:
            c = skill.get("c") or 0.0
            k = skill.get("k")
            if c > 0 and k is not None:
                num += k * c
                den += c
        k_value = round(num / den, 1) if den > 0 and c_value > 0 else None
        bars.append(
            {
                "domain": domain,
                "title": domain_titles.get(domain, domain),
                "earned_total": round(earned_total, 1),
                "passed_total": round(passed_total, 1),
                "c": round(c_value, 1),
                "k": k_value,
                "segments": segments,
            }
        )
    return roadmap, bars


def markdown_report(state, course):
    lines = ["# ML Trainer · отчёт для разбора", "", f"Курс — {course['title']}", ""]
    for day in course["days"]:
        sections = {s["id"] for s in day["sections"]}
        minutes = (
            sum(t["seconds"] for t in state["ticks"] if t["section"] in sections) / 60
        )
        lines.append(
            f"## {day['title']}\n\nПлан {day['minutes_total']} мин · активное время {minutes:.1f} мин · P {day['progress']}%\n"
        )
    lines += ["## Навыки", "", "|Навык|M|D|C|K|R|", "|---|---:|---:|---:|---:|---:|"]
    for s in state["stats"]:
        lines.append(
            "|"
            + "|".join(
                str(s[f]) if s[f] is not None else "—"
                for f in ("title", "m", "d", "c", "k", "r")
            )
            + "|"
        )
    lines += [
        "",
        "M — набранные баллы, D — проверяемый вес, C — подтверждённость, K — результат контроля, R — актуальность.",
        "",
        "## Для устного разбора",
        "",
        "Задавай по одному вопросу. Меняй сюжет и жди ответа. Уточняй обоснование и граничные случаи.",
        "",
    ]
    seen = set()
    for row in state["history"]:
        note = state["notes"].get(row["item"], {})
        if row["item"] not in seen and (
            row["score"] < 1 or row["factor"] < 1 or note.get("unsure")
        ):
            lines.append("- " + row["prompt"])
            seen.add(row["item"])
    from .assistant_api import sanitized

    return sanitized("\n".join(lines))


def checkpoint(conn, data, course):
    state = dashboard(conn, data)
    values = {
        s["id"]: [s[k] for k in ("m", "d", "c", "k", "r", "upper")]
        for s in state["stats"]
    }
    event = conn.execute("SELECT MAX(id) FROM attempts").fetchone()[0]
    if event:
        conn.execute(
            "INSERT OR REPLACE INTO study_timeline(event,snapshot) VALUES(?,?)",
            (event, json.dumps(values)),
        )
    for day in course["days"]:
        if day["progress"] == 100:
            conn.execute(
                "INSERT OR IGNORE INTO day_history(day,revision,snapshot) VALUES(?,?,?)",
                (
                    day["id"],
                    day.get("revision", 1),
                    json.dumps(state["summary"][day["id"]]),
                ),
            )
