import json, threading
from fastapi import HTTPException, Request
from . import assistant_api as ai, llm, study, variants, exam


def spending(conn):
    paid, unknown, reserved = conn.execute("""SELECT COALESCE(SUM(cost),0),
    COALESCE(SUM(cost IS NULL),0),COALESCE(SUM(CASE WHEN cost IS NULL THEN estimate ELSE 0 END),0)
    FROM ai_calls WHERE state!='local' AND date(created_at,'localtime')=date('now','localtime')""").fetchone()
    return dict(spent=paid, reserved=reserved, unknown=unknown)


def put(conn, k, v):
    conn.execute("INSERT OR REPLACE INTO preferences VALUES(?,?)", (k, v))


def install(app, database, cached, available, Question, Note, view):
    lock = threading.Lock()

    @app.get("/api/ai")
    def config(context: str = "general"):
        with database(write=False) as conn:
            available(conn)
            chats = [
                dict(
                    kind=k,
                    question=q,
                    reply=r,
                    input=i,
                    output=o,
                    cost=c,
                    at=d,
                    model=m,
                    state=s,
                )
                for k, q, r, i, o, c, d, m, s in conn.execute(
                    "SELECT kind,question,reply,input_tokens,output_tokens,cost,created_at,model,state FROM ai_calls WHERE context=? AND kind!='grade' AND state!='local' ORDER BY id DESC LIMIT 30",
                    (context,),
                )
            ]
            cfg = ai.settings(conn)
            day = spending(conn)
        bal = llm.balance(cfg["endpoint"]) if cfg["enabled"] else None
        return dict(**cfg, **day, chats=chats, balance=bal)

    @app.post("/api/ai/settings")
    def configure(cfg: ai.Config):
        with database() as conn:
            available(conn)
            put(conn, "ai", cfg.model_dump_json())
        return dict(ok=True)

    @app.post("/api/ai/key/{action}")
    async def credential(action: str, request: Request):
        if action not in ("write", "delete"):
            raise HTTPException(404)
        with database() as conn:
            available(conn)
        raw = await request.body()
        if len(raw) > 1024:
            raise HTTPException(422, "Некорректный ключ")
        try:
            body = json.loads(raw)
        except ValueError:
            raise HTTPException(422, "Ожидался JSON") from None
        if not isinstance(body, dict) or body.get("confirm") is not True:
            raise HTTPException(422, "Нужно подтверждение")
        llm.vault(action, body.get("key", ""))
        return dict(ok=True)

    @app.post("/api/ai/clear")
    def clear(body: Question):
        with database() as conn:
            available(conn)
            conn.execute(
                "UPDATE ai_calls SET question='',reply='',context='' WHERE context=? AND kind!='grade'",
                (body.item,),
            )
        return dict(ok=True)

    @app.post("/api/ai/mark/{item}/{level}")
    def mark(item: str, level: int):
        if level not in (0, 25, 50, 75):
            raise HTTPException(422, "Неизвестный уровень")
        with database() as conn:
            available(conn)
            t = cached(conn)["tasks"].get(item)
            if not t:
                raise HTTPException(404)
            variants.require(conn, t)
            study.assist(conn, variants.task_key(t), level / 100)
        return dict(ok=True)

    @app.post("/api/ai/preview")
    def preview(req: Question):
        with database(write=False) as conn:
            available(conn)
            meta = ai.prepare(conn, cached(conn), req)[2]
            meta.update(spending(conn))
        return meta

    @app.post("/api/ai/send")
    def ask(req: Question):
        if not lock.acquire(False):
            raise HTTPException(409, "Запрос уже выполняется.")
        try:
            with database() as conn:
                available(conn)
                data = cached(conn)
                payload, body, meta = ai.prepare(conn, data, req)
                cfg = ai.settings(conn)
                spent = spending(conn)
                if cfg["budget"] and (
                    meta["cost"] is None
                    or spent["unknown"]
                    or spent["spent"] + meta["cost"] > cfg["budget"]
                ):
                    raise HTTPException(
                        409,
                        "Превышен дневной лимит или расход неизвестен. Проверьте стоимость и настройки лимита.",
                    )
                if not cfg["enabled"]:
                    raise HTTPException(
                        503, "Отправка выключена. Включите её в настройках помощника."
                    )
                ticket = conn.execute(
                    """INSERT INTO ai_calls(token,context,kind,attempt,model,prompt_version,question,estimate,state,tariff)
                VALUES(?,?,?,?,?,?,?,?,'sending',?)""",
                    (
                        None,
                        meta["context"],
                        req.kind,
                        req.attempt,
                        payload["model"],
                        ai.VERSION,
                        ai.sanitized(req.question) if req.kind != "grade" else "",
                        meta["cost"],
                        json.dumps(
                            list(ai.prices(cfg,payload["model"]))
                        ),
                    ),
                ).lastrowid
            try:
                reply, usage = ai.send(dict(payload,_endpoint=cfg["endpoint"]), True)
            except HTTPException as e:
                with database() as conn:
                    conn.execute(
                        "UPDATE ai_calls SET state=? WHERE id=?",
                        ("local" if e.status_code in (400, 422, 503) else "unknown", ticket),
                    )
                raise
            inp, out = usage.get("prompt_tokens"), usage.get("completion_tokens")
            if type(inp) != int or not 0 <= inp < 10**9:
                inp = None
            if type(out) != int or not 0 <= out < 10**9:
                out = None
            amount = ai.cost(cfg, payload["model"], inp, out)
            failure = None
            result = None
            raw_reply = reply
            reply = ai.sanitized(reply) if req.kind != "grade" else reply
            if not reply.strip():
                failure = HTTPException(
                    422,
                    "Ответ пуст или оборван. Проверьте расход и лимит ответа. Повтор только вручную.",
                )
            elif req.kind == "grade":
                try:
                    score, result = ai.grade(reply, body)
                    result.update(
                        model=payload["model"],
                        cost=amount,
                        input_tokens=inp,
                        output_tokens=out,
                    )
                    reply = result["feedback"]
                except HTTPException as err:
                    failure = err
            with database() as conn:
                if result and not failure:
                    row = conn.execute(
                        "SELECT score,review,dispute,pending FROM attempts WHERE id=?",
                        (req.attempt,),
                    ).fetchone()
                    if (
                        not row
                        or not (row[3] or row[2])
                        or row[2] != body.get("comment")
                    ):
                        failure = HTTPException(
                            409, "Оценка уже изменилась. Ответ сохранён без перезаписи."
                        )
                    else:
                        if row[1]:
                            conn.execute(
                                "INSERT INTO ai_reviews(attempt,score,payload,reason) VALUES(?,?,?,?)",
                                (req.attempt, row[0], row[1], row[2]),
                            )
                        conn.execute(
                            "UPDATE attempts SET score=?,pending=0,review=?,critical=?,dispute=NULL WHERE id=?",
                            (
                                score,
                                json.dumps(result, ensure_ascii=False),
                                int(result["critical"]),
                                req.attempt,
                            ),
                        )
                        conn.execute(
                            """UPDATE progress SET score=? WHERE item=? AND ?=(SELECT MAX(id) FROM attempts WHERE item=progress.item AND mode='practice')""",
                            (score, meta["context"], req.attempt),
                        )
                if not failure and req.item.startswith("livecoding:") and req.kind in ("hint","error","help","example","solution"):
                    from .livecoding import help_used
                    help_used(conn,req.item.split(":",1)[1])
                elif not failure and req.kind in (
                    "help",
                    "hint",
                    "error",
                    "example",
                    "solution",
                ):
                    study.assist(conn, meta["context"], meta["factor"])
                conn.execute(
                    "UPDATE ai_calls SET state=?,input_tokens=?,output_tokens=?,cost=?,reply=? WHERE id=?",
                    (
                        "review" if failure else "done",
                        inp,
                        out,
                        amount,
                        raw_reply if req.kind == "grade" else reply,
                        ticket,
                    ),
                )
                control_started = bool(exam.active(conn))
                if result and not failure and not control_started:
                    data = cached(conn)
                    study.checkpoint(conn, data, view(conn, data))
                day = spending(conn)
                if control_started:
                    failure = HTTPException(
                        409, "Начат контроль. Результат доступен после его завершения."
                    )
            bal = llm.balance(cfg["endpoint"], fresh=True)
            if failure and req.kind == "grade" and raw_reply and not control_started:
                return dict(reply=raw_reply, warning="Оценка не принята. " + str(failure.detail),
                            input=inp, output=out, cost=amount, review=None, balance=bal, **day)
            if failure:
                raise failure
            return dict(
                reply=reply, input=inp, output=out, cost=amount, review=result, balance=bal, **day
            )
        finally:
            lock.release()

    @app.post("/api/dispute/{attempt}")
    def dispute(attempt: int, body: Note):
        with database() as conn:
            available(conn)
            if not body.reason.strip():
                raise HTTPException(422, "Укажите причину")
            if not conn.execute(
                "UPDATE attempts SET dispute=? WHERE id=? AND review IS NOT NULL AND dispute IS NULL",
                (body.reason, attempt),
            ).rowcount:
                raise HTTPException(409, "Нет оценки или она уже оспорена.")
            data = cached(conn)
            study.checkpoint(conn, data, view(conn, data))
        return {"ok": True}

    @app.get("/api/ai/reviews")
    def reviews():
        with database(write=False) as conn:
            available(conn)
            prior = {}
            for aid, s, r, d in conn.execute(
                "SELECT attempt,score,payload,reason FROM ai_reviews ORDER BY id DESC"
            ):
                prior.setdefault(aid, []).append(
                    dict(score=s, review=json.loads(r), dispute=d)
                )
            rows = [
                dict(
                    aid=i,
                    item=key.split("@")[0],
                    mode=m,
                    pending=bool(p or d),
                    at=at,
                    dispute=d,
                    score=s,
                    review=json.loads(r) if r else None,
                    previous=prior.get(i, []),
                    answer=json.loads(a),
                )
                for i, key, m, p, d, s, r, at, a in conn.execute("""SELECT id,item,mode,pending,dispute,score,review,created_at,answer FROM attempts
                    WHERE task_type IN ('written','review') AND (pending=1 OR review IS NOT NULL) ORDER BY id DESC""")
            ]
        return rows
