"""Create a verified SQLite snapshot before the first schema change, even without launch.py."""

from contextlib import closing
from datetime import datetime
import sqlite3
from threading import Lock
from uuid import uuid4

lock = Lock()


CURRENT_SCHEMA_VERSION = 11


def current(conn):
    return conn.execute("PRAGMA user_version").fetchone()[0] >= CURRENT_SCHEMA_VERSION


def before_upgrade(db):
    if not db.is_file() or not db.stat().st_size:
        return
    with lock, closing(sqlite3.connect(db)) as source:
        if current(source):
            return
        folder = db.parent / "backups"
        folder.mkdir(exist_ok=True)
        path = folder / (
            (
                "before-11-"
            )
            + datetime.now().strftime("%Y%m%d-%H%M%S")
            + "-"
            + uuid4().hex[:6]
            + ".sqlite"
        )
        temp = path.with_suffix(".tmp")
        with closing(sqlite3.connect(temp)) as target:
            source.backup(target)
            if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise RuntimeError(
                    "Резервная копия не прошла проверку. Обновление отменено."
                )
        temp.replace(path)
