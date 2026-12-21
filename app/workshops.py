"""Separate, optional practicals. No dependency on day order or mastery/confirmation."""

from pathlib import Path
import json
import yaml
from fastapi import HTTPException
from pydantic import BaseModel, Field
from . import compose_labs as labs, images, docker_runtime as dr, extras

ROOT = Path(__file__).resolve().parents[1] / "workshops"
CHECKS = {
    "airflow": {
        "tasks": "Состав DAG",
        "graph": "Зависимости",
        "run1": "Запуск и XCom",
        "run2": "Повторный запуск",
    },
    "mlflow": {
        "runs": "Три запуска",
        "params": "Параметры",
        "metrics": "ROC-AUC",
        "artifacts": "Сохранённые модели",
        "best": "Выбор глубины",
    },
    "http": {"retry": "Повтор после 503", "value": "Среднее"},
}


class Work(BaseModel):
    answer: str = Field(max_length=100000)


class Document(BaseModel):
    name: str = Field(max_length=500)
    data: str = Field(max_length=12000000)


def catalog():
    data = yaml.safe_load((ROOT / "catalog.yaml").read_text("utf8"))
    for entry in data.values():
        src = (ROOT / entry["file"]).resolve()
        if not src.is_relative_to(ROOT):
            raise ValueError("Файл вне комплекта")
        entry["initial"] = src.read_text("utf8")
    return data


def evaluate(kind, answer, action):
    item = catalog().get(kind)
    if not item or action not in ("trial", "check", "live"):
        raise HTTPException(404, "Неизвестный практикум или действие.")
    if not answer.strip():
        raise HTTPException(422, "Заполните редактор.")
    if kind in ("compose", "volume"):
        return (labs.run if action == "live" else labs.check)(answer, kind == "volume")
    if action == "live":
        raise HTTPException(
            422, "Для этого задания доступна проверка внутри контейнера."
        )
    trial = action == "trial"
    name = item["editor"]
    routes = (
        [
            dict(
                method="GET",
                path="/values",
                responses=[
                    dict(status=503),
                    dict(status=200, json=dict(values=[2, 4, 9])),
                ],
            )
        ]
        if kind == "http"
        else []
    )
    body = dict(
        sources={name: answer},
        inputs={},
        entry=name,
        outputs={},
        tests=[],
        seed=17,
        http=routes,
        trial=trial,
        runtime=item["runtime"],
        workshop=kind,
        verifier=Path(__file__).with_name("lab_checks.py").read_text("utf8"),
    )
    response = dr.execute_json("project_worker.py", body, 180, item["runtime"])
    if not isinstance(response.get("results"), dict) or not (
        response.get("error") or response["results"]
    ):
        raise HTTPException(503, "Стенд не вернул критерии.")
    rows = [
        dict(
            case=label,
            passed=response["results"].get(k) == 1,
            error=str(response.get("feedback", {}).get(k, "Не выполнено"))[:350],
        )
        for k, label in CHECKS[kind].items()
    ]
    points = response.get("points", [])
    if not (
        isinstance(points, list)
        and len(points) <= 3
        and all(
            isinstance(p, list)
            and len(p) == 2
            and type(p[0]) == int
            and p[0] in (2, 4, 8)
            and type(p[1]) in (int, float)
            and 0 <= p[1] <= 1
            for p in points
        )
    ):
        points = []
    return dict(
        result="passed"
        if not response.get("error") and all(c["passed"] for c in rows)
        else "failed",
        mode="trial" if trial else "docker",
        cases=[] if trial else rows,
        points=points,
        log=(
            str(response.get("log", "")) + "\n" + str(response.get("error", ""))
        ).strip()[:8500],
        previews=response.get("previews", []) if trial else [],
    )


def install(app, database):
    def allowed():
        with database() as conn:
            extras.available(conn)

    @app.post("/api/preview")
    def preview(doc: Document):
        allowed()
        ext = Path(doc.name).suffix[1:].lower()
        if ext not in ("pdf", "docx", "xlsx", "parquet"):
            raise HTTPException(422, "Этот формат не поддерживает предпросмотр.")
        return dr.execute_json(
            "preview_worker.py", dict(format=ext, data=doc.data), 30, "tabular"
        )

    @app.get("/api/workshops")
    def index():
        with database(write=False) as conn:
            extras.available(conn)
            history = [
                dict(kind=k, time=t, **json.loads(v))
                for k, v, t in conn.execute(
                    "SELECT workshop,outcome,created_at FROM lab_attempts ORDER BY id DESC LIMIT 50"
                )
            ]
        return dict(
            items=catalog(),
            history=history,
            stands={k: labs.public(v) for k, v in list(labs.OPEN.items())},
        )

    @app.post("/api/environment")
    def environment():
        allowed()
        return images.probe()

    @app.post("/api/workshops/{kind}/{action}")
    def work(kind: str, action: str, body: Work):
        allowed()
        outcome = evaluate(kind, body.answer, action)
        if action != "trial":
            with database() as conn:
                extras.available(conn)
                conn.execute(
                    "INSERT INTO lab_attempts(workshop,answer,outcome) VALUES(?,?,?)",
                    (kind, body.answer, json.dumps(outcome, ensure_ascii=False)),
                )
        return outcome

    @app.post("/api/stand/{kind}/{action}")
    def stand(kind: str, action: str):
        if kind not in labs.PORTS or action not in ("open", "close"):
            raise HTTPException(404, "Стенд не найден.")
        if action == "close":
            return labs.stop(kind)
        with database() as conn:
            extras.available(conn)
            row = conn.execute(
                "SELECT outcome FROM lab_attempts WHERE workshop=? ORDER BY id DESC LIMIT 1",
                (kind,),
            ).fetchone()
        points = json.loads(row[0]).get("points") if row and kind == "mlflow" else None
        return labs.start(kind, points)
