"""Fixed demonstrations only. No submitted DAGs, pickles, files or commands."""

import signal
import os, sys, subprocess, shutil, json
from pathlib import Path

signal.alarm(1800)


def cli(*args):
    subprocess.run([sys.executable, "-m", "airflow", *args], check=True)


if sys.argv[1] == "airflow":
    home = Path("/tmp/airflow")
    (home / "dags").mkdir(parents=True, exist_ok=True)
    shutil.copy("/opt/trainer/dag.py", home / "dags/equipment.py")
    cli("db", "migrate")
    cli(
        "users",
        "create",
        "--username",
        "student",
        "--password",
        os.environ.pop("LAB_PASSWORD"),
        "--firstname",
        "ML",
        "--lastname",
        "Trainer",
        "--role",
        "User",
        "--email",
        "student@localhost.invalid",
    )
    cli("dags", "reserialize")
    scheduler = subprocess.Popen([sys.executable, "-m", "airflow", "scheduler"])
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "airflow",
            "webserver",
            "--port",
            "8080",
            "--workers",
            "1",
        ],
    )
elif sys.argv[1] == "mlflow":
    import mlflow

    uri = "sqlite:////tmp/metrics.db"
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment("ML Trainer")
    for depth, auc in json.loads(os.environ["LAB_POINTS"]):
        with mlflow.start_run(run_name="depth-" + str(depth)):
            mlflow.log_param("max_depth", depth)
            mlflow.log_metric("roc_auc", auc)
    os.execvp(
        "mlflow",
        [
            "mlflow",
            "server",
            "--host",
            "0.0.0.0",
            "--port",
            "8080",
            "--workers",
            "1",
            "--backend-store-uri",
            uri,
            "--allowed-hosts",
            "127.0.0.1:18766",
            "--x-frame-options",
            "NONE",
        ],
    )
