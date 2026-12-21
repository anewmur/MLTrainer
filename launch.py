"""Windows launcher, also usable on other platforms with dependencies installed."""

from contextlib import closing, contextmanager
from datetime import date
import os
from pathlib import Path
import socket
import sqlite3
import sys
import threading
import time
import urllib.request
import webbrowser
import uvicorn

ROOT = Path(__file__).resolve().parent


def backup(profile):
    profile.mkdir(parents=True, exist_ok=True)
    db = profile / "progress.sqlite"
    if not db.is_file():
        return
    folder = profile / "backups"
    folder.mkdir(exist_ok=True)
    with closing(sqlite3.connect(db)) as source:
        columns = {r[1] for r in source.execute("PRAGMA table_info(attempts)")}
        prefix = "daily" if "critical" in columns else "migration"
        name = prefix + "-" + date.today().isoformat() + ".sqlite"
        path = folder / name
        if path.exists():
            return
        temp = path.with_suffix(".tmp")
        with closing(sqlite3.connect(temp)) as target:
            source.backup(target)
            if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise RuntimeError("Ошибка проверки резервной копии")
        temp.replace(path)
        # Keep daily snapshots separate from backups taken before a schema change.
        for old in sorted(folder.glob(prefix + "-????-??-??.sqlite"), reverse=True)[
            7 if prefix == "daily" else 3 :
        ]:
            old.unlink()


def open_page(port):
    for _ in range(100):
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/", timeout=0.4
            ) as response:
                if response.status == 200:
                    webbrowser.open(f"http://127.0.0.1:{port}/")
                    return
        except OSError:
            time.sleep(0.15)


@contextmanager
def single_instance(profile):
    """The OS releases the lock even after a crash. Only byte zero is locked."""
    profile.mkdir(parents=True, exist_ok=True)
    with (profile / "server.lock").open("a+b", buffering=0) as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            # Port is published after binding and before startup.
            for _ in range(50):
                lock.seek(1)
                raw = lock.read(6).strip()
                if raw.isdigit() and 0 < int(raw) <= 65535:
                    port = int(raw)
                    print(f"Уже запущено — http://127.0.0.1:{port}/", flush=True)
                    if "--no-browser" not in sys.argv:
                        open_page(port)
                    yield None
                    return
                time.sleep(0.1)
            raise RuntimeError(
                "Профиль занят. Проверьте окно запущенного тренажёра."
            ) from exc
        lock.truncate(1)
        try:
            yield lock
        finally:
            lock.truncate(1)


def main():
    profile = ROOT / "userdata"
    if not (profile / "progress.sqlite").exists() and os.environ.get("LOCALAPPDATA"):
        profile = Path(os.environ["LOCALAPPDATA"]) / "MLTrainer" / "userdata"
    profile = Path(os.environ.setdefault("MLTRAINER_PROFILE", str(profile)))
    with single_instance(profile) as lock:
        if lock is not None:
            serve(profile, lock)


def serve(profile, lock):
    backup(profile)
    print("Профиль:", profile)
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", 8000))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        lock.write(str(port).encode("ascii"))
        print(f"ML Trainer — http://127.0.0.1:{port}/", flush=True)
        if "--no-browser" not in sys.argv:
            threading.Thread(target=open_page, args=(port,), daemon=True).start()
        uvicorn.Server(uvicorn.Config("app.main:app", access_log=False)).run(
            sockets=[sock]
        )


if __name__ == "__main__":
    main()
