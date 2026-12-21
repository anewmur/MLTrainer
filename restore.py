"""Restore a trusted personal archive into a new folder. Existing files are never replaced."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile


def restore(archive, target):
    target = Path(target).resolve()
    if target.exists():
        raise FileExistsError("Нужна новая папка для восстановления")
    with zipfile.ZipFile(archive) as source:
        manifest = json.loads(source.read("manifest.json"))
        if manifest["schema"] != 1:
            raise ValueError("Неизвестная версия архива")
        items = manifest["sha256"]
        if (
            "userdata/progress.sqlite" not in items
            or "courses/ML-Engineer/course.yaml" not in items
        ):
            raise ValueError("Архив неполон")
        if len(set(source.namelist())) != len(source.namelist()) or set(
            source.namelist()
        ) != set(items) | {"manifest.json"}:
            raise ValueError("Состав архива расходится с манифестом")
        paths = set()
        for name, expected in items.items():
            dest = target / name
            if (
                not (
                    name == "userdata/progress.sqlite"
                    or name.startswith("courses/ML-Engineer/")
                )
                or any(
                    element in {"", ".", ".."}
                    or element.endswith((" ", "."))
                    or Path(element).is_reserved()
                    for element in name.split("/")
                )
                or ":" in name
                or "\\" in name
                or dest in paths
                or not dest.resolve().is_relative_to(target)
            ):
                raise ValueError("Некорректный путь")
            paths.add(dest)
            if hashlib.sha256(source.read(name)).hexdigest() != expected:
                raise ValueError("Повреждение файла " + name)
        total = sum(i.file_size for i in source.infolist())
        if shutil.disk_usage(target.parent).free < total + 12 * 1024**2:
            raise ValueError("Недостаточно места")
        root = Path(__file__).resolve().parent
        target.mkdir()
        for name in items:
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as file:
                file.write(source.read(name))
        shutil.copytree(
            root / "app", target / "app", ignore=shutil.ignore_patterns("__pycache__")
        )
        for directory in ("workshops", "runtime"):
            shutil.copytree(
                root / directory,
                target / directory,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        for name in (
            "prepare.py",
            "prepare.cmd",
            "docker_check.py",
            "docker_check.cmd",
            "STEP6.md",
            "STEP7.md",
            "MLTrainer-Audit-Step8.md",
            "MLTrainer-Step9.md",
            "launch.py",
            "restore.py",
            "requirements.txt",
            "start.cmd",
            "start.ps1",
            "README.md",
            "LICENSES.txt",
        ):
            shutil.copyfile(root / name, target / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("target")
    args = parser.parse_args()
    restore(args.archive, args.target)
    print("Копия проверена и восстановлена. Откройте start.cmd в новой папке.")
