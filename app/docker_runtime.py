"""Launch isolated checks. There is deliberately no host execution fallback."""

import json
from . import images
from pathlib import Path
import shutil
import subprocess
from threading import Lock, Thread
from uuid import uuid4

from fastapi import HTTPException


OUTPUT_LIMIT = 256 * 1024
CHECK_TIMEOUT = 30
RUN_LOCK = Lock()
WORKER = Path(__file__).with_name("check_worker.py")


def _cleanup(executable, name):
    try:
        # Retry after a cancelled CLI call, which may have raced container creation.
        subprocess.run(
            [executable, "rm", "-f", name], capture_output=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


def _bounded_run(command, payload, timeout=CHECK_TIMEOUT, limit=OUTPUT_LIMIT):
    outputs = [bytearray(), bytearray()]
    limit_hit = [False, False]
    with subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ) as proc:

        def drain(stream, index):
            while chunk := stream.read1(8192):
                size = limit - len(outputs[index])
                outputs[index].extend(chunk[:size])
                if len(chunk) > size:
                    limit_hit[index] = True
                    proc.kill()
                    break

        def send():
            try:
                with proc.stdin:
                    proc.stdin.write(payload)
            except (BrokenPipeError, OSError):
                pass

        threads = [
            Thread(target=drain, args=(proc.stdout, 0), daemon=True),
            Thread(target=drain, args=(proc.stderr, 1), daemon=True),
            Thread(target=send, daemon=True),
        ]
        for thread in threads:
            thread.start()
        timed_out = False
        try:
            proc.wait(timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            proc.wait()
        for thread in threads:
            thread.join()
    return proc.returncode, outputs, timed_out, any(limit_hit)


ACTIVE = {}
STATE = Lock()


def cancel():
    with STATE:
        active = dict(ACTIVE)
        if active:
            ACTIVE["cancelled"] = True
    if active:
        if "compose" in active:
            from .compose_labs import down

            down(active["docker"], *active["compose"])
        else:
            _cleanup(active["docker"], active["name"])
    return {"cancelled": bool(active)}


def configured(runtime):
    return bool(shutil.which("docker") and images.image_id(runtime))


def execute_json(worker, body, timeout=CHECK_TIMEOUT, runtime="python"):
    docker, image = images.require(runtime)
    project = worker == "project_worker.py"
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if len(payload) > 18 * 1024**2:
        raise HTTPException(422, "Код и входы превышают лимит размера проверки.")
    if not RUN_LOCK.acquire(blocking=False):
        raise HTTPException(409, "Дождитесь завершения текущей проверки.")
    name = f"mltrainer-{uuid4().hex}"
    command = [
        docker,
        "run",
        "--rm",
        "--pull=never",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--memory=4g" if project else "--memory=2g",
        "--memory-swap=4g" if project else "--memory-swap=2g",
        "--cpus=2",
        "--pids-limit=128",
        "--log-driver=none",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=512m",
        "--entrypoint=python",
        "-i",
        image,
        "-I",
        "-B",
        "-c",
        WORKER.with_name(worker).read_text(encoding="utf-8"),
    ]
    try:
        with STATE:
            ACTIVE.update(name=name, docker=docker, cancelled=False)
        status, outputs, timed_out, limited = _bounded_run(
            command,
            payload,
            timeout,
            14 * 1024**2 if worker == "project_worker.py" else OUTPUT_LIMIT,
        )
    except OSError as exc:
        raise HTTPException(503, "Команда Docker недоступна.") from exc
    finally:
        _cleanup(docker, name)
        with STATE:
            cancelled = ACTIVE.get("cancelled", False)
            ACTIVE.clear()
        RUN_LOCK.release()
    if cancelled:
        raise HTTPException(409, "Запуск отменён.")
    if timed_out or limited:
        raise HTTPException(408, "Превышено время или объём вывода.")
    if status == 137:
        raise HTTPException(
            503, "Контейнер остановлен. Проверьте доступную память Docker."
        )
    if status != 0:
        raise HTTPException(
            503, "Проверка прервалась. Проверьте Docker, образ и лимиты среды."
        )
    try:
        response = json.loads(outputs[0])
        if project and not isinstance(response, dict):
            raise ValueError
        if project and response.get("infra"):
            raise HTTPException(503, "Ошибка среды. " + str(response["infra"])[:350])
        return response
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(503, "Некорректный результат среды.") from exc


def run_isolated(source, rules):
    try:
        cases = execute_json("check_worker.py", {"source": source, "check": rules})
        if (
            not isinstance(cases, list)
            or len(cases) != len(rules["cases"])
            or any(
                not isinstance(case, dict) or type(case.get("passed")) is not bool
                for case in cases
            )
        ):
            raise ValueError("Invalid worker result")
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(
            503, "Среда вернула некорректный результат проверки."
        ) from exc
    return {
        "result": "passed" if all(case["passed"] for case in cases) else "failed",
        "cases": [
            {
                "case": i,
                "passed": case["passed"],
                "error": str(case.get("error", ""))[:80],
            }
            for i, case in enumerate(cases, 1)
        ],
    }
