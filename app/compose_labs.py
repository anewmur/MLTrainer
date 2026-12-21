"""Limited Compose exercises. User YAML is compared locally, never passed to a CLI."""

from copy import deepcopy
import json, os, re, secrets, subprocess, tempfile, time
from pathlib import Path
from threading import Lock, Timer
from uuid import uuid4
import yaml
from fastapi import HTTPException
from . import images, docker_runtime as dr

CMD = ["python", "/opt/trainer/fixture.py"]
URL = "http://data:8000/values"
HEALTH = {
    "test": ["CMD", *CMD, "health"],
    "interval": "2s",
    "timeout": "3s",
    "retries": 15,
}


def template(store):
    worker = dict(
        image="mltrainer-core:6",
        command=[*CMD, "train"],
        environment={"DATA_URL": URL},
        depends_on={"data": {"condition": "service_healthy"}},
    )
    services = dict(
        data=dict(
            image="mltrainer-core:6",
            command=[*CMD, "serve"],
            healthcheck=deepcopy(HEALTH),
        ),
        trainer=worker,
    )
    cfg = dict(services=services)
    if store:
        cfg["volumes"] = {"metrics": {}}
        worker["volumes"] = ["metrics:/results"]
        services["report"] = dict(
            image="mltrainer-core:6",
            command=[*CMD, "read"],
            depends_on={"trainer": {"condition": "service_completed_successfully"}},
            volumes=["metrics:/results:ro"],
        )
    return cfg


class Strict(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("Для этого упражнения раскройте YAML-ссылки.")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        keys = set()
        for k, _ in node.value:
            key = self.construct_object(k)
            if type(key) != str or key in keys:
                raise ValueError(
                    f"Повтор или недопустимый ключ в строке {k.start_mark.line + 1}"
                )
            keys.add(key)
        return super().construct_mapping(node, deep)


def check(text, store=False):
    return validate(text, store)[0]


def validate(text, store):
    data = None
    cases = []

    def add(name, passed, error):
        cases.append(
            dict(case=name, passed=bool(passed), error="" if passed else error)
        )

    try:
        if len(text) > 12000:
            raise ValueError("Максимум 12 000 символов.")
        data = yaml.load(text, Loader=Strict)
        if not isinstance(data, dict):
            raise ValueError("Ожидается YAML-объект с разделом services.")
        contract = template(store)

        def walk(a, b, prefix):
            if type(b) == dict:
                if not isinstance(a, dict):
                    add(prefix, False, "Требуется словарь с именованными полями.")
                    return
                for extra in a.keys() - b.keys():
                    add(
                        prefix + "." + extra,
                        False,
                        "Поле вне учебного контракта. Удалите его.",
                    )
                for k, v in b.items():
                    path = f"{prefix}.{k}" if prefix else k
                    if k == "metrics" and k in a and a[k] is None:
                        continue
                    if k not in a:
                        add(path, False, "Этот раздел отсутствует.")
                    elif k == "healthcheck":
                        h = a[k]
                        valid = (
                            isinstance(h, dict)
                            and set(h) == set(v)
                            and h["test"] == v["test"]
                            and all(
                                re.fullmatch(r"[1-5]s", str(h[field]))
                                for field in ("interval", "timeout")
                            )
                            and type(h["retries"]) == int
                            and 5 <= h["retries"] <= 30
                        )
                        add(
                            path,
                            valid,
                            "Проверьте команду health, interval и timeout (1–5s) и retries (5–30).",
                        )
                    else:
                        walk(a[k], v, path)
            else:
                error = "Верните исходные image и command."
                if prefix.endswith("DATA_URL"):
                    error = "localhost внутри trainer указывает на него самого. Нужны DNS-имя сервиса, внутренний порт 8000 и путь /values."
                if prefix.endswith("condition"):
                    error = "Запуск процесса не означает готовность. Для data дождитесь healthcheck, для trainer — успешного завершения."
                if prefix.endswith("volumes"):
                    error = "Один том metrics нужен обоим сервисам в /results. Дайте report доступ только на чтение."
                add(prefix, type(a) == type(b) and a == b, error)

        walk(data, contract, "")
    except (ValueError, TypeError, yaml.YAMLError, RecursionError) as e:
        add("YAML", False, str(e)[:350])
    return dict(
        result="passed" if all(c["passed"] for c in cases) else "failed",
        cases=cases,
        mode="static",
    ), data


def service(image, **options):
    return dict(
        image=image,
        pull_policy="never",
        user="65534:65534",
        read_only=True,
        cap_drop=["ALL"],
        security_opt=["no-new-privileges:true"],
        init=True,
        restart="no",
        tmpfs=["/tmp:rw,noexec,nosuid,nodev,size=512m,mode=1777"],
        cpus=2.0,
        pids_limit=128,
        mem_limit="2g",
        memswap_limit="2g",
        logging={"driver": "json-file", "options": {"max-size": "1m", "max-file": "1"}},
        **options,
    )


def compile_plan(image, data, store):
    safe = template(store)
    health = data["services"]["data"]["healthcheck"]
    safe["services"]["data"]["healthcheck"] = health
    safe["networks"] = {"default": {"internal": True}}
    for name, cfg in safe["services"].items():
        cfg.pop("image")
        safe["services"][name] = service(image, **cfg)
    return safe


def compose(docker, project, plan, *args, timeout=60, soft=False):
    # No inherited compose overrides or .env, no paths from the lesson or from the editor.
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "compose.json"
        path.write_text(json.dumps(plan), "utf8")
        env = {
            k: v for k, v in os.environ.items() if not k.upper().startswith("COMPOSE_")
        }
        env["COMPOSE_DISABLE_ENV_FILE"] = "1"
        try:
            proc = subprocess.run(
                [docker, "compose", "-p", project, "-f", str(path), *args],
                cwd=d,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=timeout,
                env=env,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise HTTPException(
                503,
                "Не удалось дождаться Docker Compose. Проверьте Docker Desktop и compose v2.",
            ) from e
    message = (
        (proc.stdout + b"\n" + proc.stderr).decode("utf8", "replace")[-6000:].strip()
    )
    if proc.returncode and not soft:
        raise HTTPException(503, "Docker Compose · " + message[-900:])
    return message


def down(docker, name, plan):
    compose(docker, name, plan, "down", "-v", "--timeout", "3", timeout=30)


def run(text, store):
    checked, data = validate(text, store)
    if checked["result"] != "passed":
        return checked
    docker, image = images.require("core")
    plan = compile_plan(image, data, store)
    if not dr.RUN_LOCK.acquire(False):
        raise HTTPException(409, "Уже идёт запуск.")
    name = "mlt6-" + uuid4().hex[:16]
    try:
        with dr.STATE:
            dr.ACTIVE.update(docker=docker, compose=(name, plan), cancelled=False)

        def call(*args):
            if dr.ACTIVE.get("cancelled"):
                raise HTTPException(409, "Запуск отменён.")
            return compose(docker, name, plan, *args)

        call("config", "--quiet")
        call("up", "-d", "--no-build", "--pull", "never")
        target = "report" if store else "trainer"
        call("wait", target)
        ps = call("ps", "-a")
        log = call("logs", "--no-color", "--tail", "20")
        if "MEAN=5.0" not in log or store and "SAVED=5.0" not in log:
            raise HTTPException(503, "Сервисы не подтвердили результат. " + log[-600:])
        checked.update(mode="live", log=ps + "\n\n" + log)
        checked["cases"].append(
            dict(case="Старт сервисов и чтение результата", passed=True, error="")
        )
        return checked
    finally:
        try:
            down(docker, name, plan)
        finally:
            with dr.STATE:
                dr.ACTIVE.clear()
            dr.RUN_LOCK.release()


PORTS = {"airflow": 18765, "mlflow": 18766}
LOCK = Lock()
OPEN = {}


def stop(kind, project=None):
    with LOCK:
        item = OPEN.get(kind)
        if item and (not project or item["name"] == project):
            down(item["docker"], item["name"], item["plan"])
            del OPEN[kind]
    return {"stopped": True}


def public(item):
    return {k: item[k] for k in ("url", "password", "expires", "source")}


def start(kind, points=None):
    if kind not in PORTS:
        raise HTTPException(404, "Неизвестный стенд.")
    docker, image = images.require(kind)
    with LOCK:
        if kind in OPEN:
            return public(OPEN[kind])
        port = PORTS[kind]
        password = secrets.token_urlsafe(16) if kind == "airflow" else ""
        name = "mlt6-" + uuid4().hex[:16]
        url = f"http://127.0.0.1:{port}"
        env = (
            {
                "LAB_PASSWORD": password,
                "AIRFLOW__WEBSERVER__BASE_URL": url,
                "AIRFLOW__WEBSERVER__X_FRAME_ENABLED": "True",
                "AIRFLOW__WEBSERVER__EXPOSE_CONFIG": "False",
            }
            if password
            else {"LAB_POINTS": json.dumps(points or [[2, 0.72], [4, 0.84], [8, 0.76]])}
        )
        plan = {
            "services": {
                "ui": service(
                    image,
                    ports=[f"127.0.0.1:{port}:8080"],
                    environment=env,
                    command=["python", "/opt/trainer/stand.py", kind],
                    healthcheck={
                        "test": [
                            "CMD",
                            "python",
                            "-c",
                            "import socket; socket.create_connection(('127.0.0.1',8080),2).close()",
                        ],
                        "interval": "3s",
                        "timeout": "4s",
                        "retries": 40,
                    },
                )
            }
        }
        try:
            compose(
                docker,
                name,
                plan,
                "up",
                "--wait",
                "--wait-timeout",
                "135",
                "--no-build",
                "--pull",
                "never",
                timeout=150,
            )
        except Exception:
            down(docker, name, plan)
            raise
        item = OPEN[kind] = dict(
            name=name,
            plan=plan,
            docker=docker,
            url=url,
            password=password,
            expires=int(time.time()) + 1800,
            source="Метрики последней проверки"
            if points
            else "Демонстрационные данные",
        )
        timer = Timer(1800, stop, args=(kind, name))
        timer.daemon = True
        timer.start()
        return public(item)


def shutdown():
    for k in list(OPEN):
        try:
            stop(k)
        except HTTPException:
            pass
