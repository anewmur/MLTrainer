"""Explicit, interactive image setup. Uses only Python's standard library."""

from pathlib import Path
import json, shutil, subprocess, tempfile, sys, re

ROOT = Path(__file__).resolve().parent / "runtime"
names = ["core", "tabular", "torch-cpu", "airflow", "mlflow"]


def build(name):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        for f in ("Dockerfile", "stand.py", "fixture.py", "dag.py", "tabular.txt"):
            shutil.copyfile(ROOT / f, path / f)
        tag = f"mltrainer-{name}:6"
        subprocess.run(
            ["docker", "build", "--target", name, "-t", tag, "."], cwd=path, check=True
        )
        digest = subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", tag], text=True
        ).strip()
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError("Docker image ID")
        lock = subprocess.check_output(
            [
                "docker",
                "run",
                "--rm",
                "--network=none",
                "--read-only",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--user=65534:65534",
                "--tmpfs=/tmp",
                "--entrypoint=python",
                digest,
                "-m",
                "pip",
                "freeze",
                "--all",
            ],
            timeout=60,
        )
        (ROOT / (name + ".lock")).write_bytes(lock)
        dest = ROOT / "installed.json"
        data = json.loads(dest.read_text("utf8")) if dest.exists() else {}
        data[name] = digest
        temp = dest.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=2), "utf8")
        temp.replace(dest)
        print(name, digest)


def main():
    if not shutil.which("docker"):
        sys.exit("Установите и запустите Docker Desktop с Linux-контейнерами.")
    if (
        subprocess.check_output(
            ["docker", "info", "--format", "{{.OSType}}"], timeout=12
        ).strip()
        != b"linux"
    ):
        sys.exit("Переключите Docker в режим Linux.")
    print(
        "Сборка скачает образ Python и библиотеки. Для Compose нужен core.\n1. core\n2. tabular\n3. torch-cpu\n4. Airflow\n5. MLflow\n6. Все профили\n0. Выход"
    )
    pick = input("Номера через пробел > ").split()
    if not pick or "0" in pick:
        return
    if not set(pick) <= set("123456"):
        sys.exit("Нужны номера от 1 до 6.")
    for i, name in enumerate(names, 1):
        if str(i) in pick or "6" in pick:
            build(name)
    print("Готово. В тренажёре откройте «Стенды» и проверьте среду.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        sys.exit(f"Подготовка не завершена. {e}")
