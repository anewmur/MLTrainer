"""Run local regressions serially. No Docker builds, downloads, credentials or paid requests."""

import argparse
from pathlib import Path
import subprocess
import sys
import os

ROOT = Path(__file__).resolve().parent


def run(label, *args):
    print(label, flush=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf8")
    for key in ("MLTRAINER_HOME", "MLTRAINER_PROFILE"):
        env.pop(key, None)
    r = subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode:
        print(r.stdout[-4000:])
        return False
    for line in r.stdout.splitlines():
        if line.startswith(("INFO:", "WARNING:")):
            continue
        if (
            line.startswith(("Ran ", "Chrome ", "10 days/"))
            or "OK" in line
            or "passed" in line
        ):
            print("  " + line[:230], flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--browser", action="store_true", help="Requires Playwright and local Chrome"
    )
    parser.add_argument(
        "--legacy", action="store_true", help="Requires original Step 3 ZIP and Chrome"
    )
    parser.add_argument(
        "--step8",
        action="store_true",
        help="Requires original Step 8 ZIP next to the MLTrainer directory",
    )
    args = parser.parse_args()
    checks = [
        (
            "-m",
            "unittest",
            "test_step4",
            "test_step5",
            "test_variants",
            "test_step6",
            "test_step7",
            "test_step8",
            "test_step9","test_livecoding","test_step11","test_step11_2","test_step11_3","test_step11_4","test_step11_5","test_openrouter_balance",
            "-q",
        ),
        ("smoke_test.py",),
    ]
    if args.browser:
        checks.extend(
            (f,)
            for f in [
                "browser_step11.py",
            ]
        )
    if args.legacy:
        checks.append(("upgrade_test.py",))
    if args.step8:
        checks.append(("upgrade_step9.py",))
    failures = [c[0] for c in checks if not run(" ".join(c), *c)]
    print("Docker / live API: NOT RUN")
    if failures:
        raise SystemExit("Failed: " + ", ".join(failures))
    print("Selected local checks passed.")


if __name__ == "__main__":
    main()
