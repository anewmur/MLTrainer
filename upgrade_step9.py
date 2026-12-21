"""Optional developer test using an authenticated Step 8 ZIP as an external fixture."""

import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import zipfile
from contextlib import closing
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "MLTrainer-Step8.zip"


def check(db):
    with closing(sqlite3.connect(db)) as c:
        assert c.execute("PRAGMA quick_check").fetchone() == ("ok",)
        return [
            c.execute(sql).fetchall()
            for sql in [
                "SELECT id,item,answer,score,issue_id FROM attempts ORDER BY id",
                "SELECT * FROM progress ORDER BY item",
                "SELECT * FROM practice_clock ORDER BY skill",
                "SELECT * FROM notes ORDER BY item",
                "SELECT * FROM practice_issues ORDER BY id",
                "SELECT * FROM exam_runs ORDER BY id",
            ]
        ]


def main():
    assert (
        hashlib.sha256(OLD.read_bytes()).hexdigest()
        == "dda73e0f5318304e594bf34d65b3970d645cc655af335a7d80bf79bdd00d5220"
    )
    with TemporaryDirectory() as tmp:
        with zipfile.ZipFile(OLD) as z:
            z.extractall(tmp)
        home = Path(tmp) / "MLTrainer"
        db = home / "userdata" / "progress.sqlite"
        env = dict(
            os.environ, MLTRAINER_HOME=str(home), MLTRAINER_PROFILE=str(db.parent)
        )

        def run(folder, source):
            subprocess.run(
                [sys.executable, "-c", source], cwd=folder, env=env, check=True
            )

        run(
            home,
            """from app import main,extras,exam
from test_step4 import route
main.course_data()
main.submit("identity-predict",main.Submission(revision=1,answer="1"))
route("/api/note/{item}")("default-fix@1",extras.Note(draft="draft step eight"))
with main.database() as c:c.execute("UPDATE practice_clock SET completed_at=datetime('now','-73 hours')")
work=route("/api/exam/start")(exam.Plan())
route("/api/exam/{rid}/draft")(work["id"],exam.Edit(index=0,answer="old draft",version=0))
""",
        )
        before = check(db)
        run(
            ROOT,
            """from app import main
info=main.control_overview()["session"]
assert info["questions"][0]["answer"]=="old draft"
""",
        )
        (backup,) = db.parent.glob("backups/before-9-*.sqlite")
        assert check(backup) == before == check(db)
        with closing(sqlite3.connect(backup)) as c:
            assert not c.execute(
                "SELECT 1 FROM sqlite_master WHERE name='day_plans'"
            ).fetchone()
        run(
            ROOT,
            """from app import main
from test_step4 import route
info=main.control_overview()["session"]
route("/api/exam/{rid}/finish")(info["id"],"submit",info["version"])
main.reload_course()
assert main.course_data()["days"][0]["started"]
s=route("/api/study")()
assert len(s["history"])==1 and s["notes"]["default-fix@1"]["draft"]=="draft step eight"
""",
        )
        assert len(list(db.parent.glob("backups/before-9-*.sqlite"))) == 1
        print(
            "STEP8 to STEP9 OK: verified backup, history, notes, open exam, final submission"
        )


if __name__ == "__main__":
    main()
