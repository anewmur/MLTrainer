"""Local installation manifest. Only the explicit setup assistant builds images."""

from pathlib import Path
import json, os, re, shutil, subprocess
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "runtime" / "installed.json"
PROFILES = ("core", "tabular", "torch-cpu", "airflow", "mlflow")
ID = re.compile(r"sha256:[0-9a-f]{64}")


def profile(name):
    return {"python": "core", "sklearn": "tabular", "torch": "torch-cpu"}.get(
        name, name
    )


def installed():
    try:
        data = json.loads(MANIFEST.read_text("utf8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def image_id(runtime):
    name = profile(runtime)
    for alias in dict.fromkeys(
        (runtime, name, "python" if name == "core" else runtime)
    ):
        key = re.sub("[^A-Z0-9]", "_", alias.upper())
        value = os.getenv(f"MLTRAINER_{key}_IMAGE")
        if value:
            return value if ID.fullmatch(value) else None
    value = installed().get(name)
    if name in PROFILES and isinstance(value, str) and ID.fullmatch(value):
        return value


def require(runtime):
    docker = shutil.which("docker")
    if not docker:
        raise HTTPException(
            503,
            "Docker не найден. Нужен Docker Desktop в режиме Linux. Ответ сохранён как черновик.",
        )
    image = image_id(runtime)
    if not image:
        raise HTTPException(
            503,
            f"Нет образа {profile(runtime)}. Запустите prepare.cmd и выберите профиль.",
        )
    return docker, image


def probe():
    docker = shutil.which("docker")

    def query(*args):
        if not docker:
            return ""
        try:
            r = subprocess.run([docker, *args], capture_output=True, timeout=6)
            if r.returncode == 0:
                return r.stdout.decode("utf8", "replace").strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
        return ""

    engine = query("info", "--format", "{{.OSType}}")
    compose = query("compose", "version", "--short")
    ids = {p: image_id(p) for p in PROFILES}
    local = (
        set(query("image", "ls", "--no-trunc", "--format", "{{.ID}}").splitlines())
        if engine == "linux"
        else set()
    )
    return dict(
        cli=bool(docker),
        engine=engine,
        compose=compose,
        disk=round(shutil.disk_usage(ROOT).free / 1024**3, 1),
        profiles={
            p: "ready" if v in local else "missing" if v else "unset"
            for p, v in ids.items()
        },
    )
