"""Only read as text by the host. Executed inside a disposable container."""


def assess(kind, scope, request_log, trial):
    scores = {}
    feedback = {}
    points = []

    def expect(name, ok, message):
        scores[name] = int(bool(ok))
        if not ok:
            feedback[name] = message

    if kind == "airflow":
        from datetime import datetime, timezone

        dag = scope.get("pipeline")
        ids = set(getattr(dag, "task_ids", []))
        expect(
            "tasks",
            ids == {"load", "fit", "validate"} and dag.dag_id == "equipment",
            "Проверьте dag_id, имена и число задач.",
        )
        graph = scores["tasks"] and all(
            dag.get_task(t).upstream_task_ids == parents
            for t, parents in [
                ("load", set()),
                ("fit", {"load"}),
                ("validate", {"fit"}),
            ]
        )
        expect(
            "graph",
            graph,
            "Нужна цепочка load → fit → validate без пропущенных связей.",
        )
        if graph:
            for i, day in enumerate([2, 3]):
                try:
                    run = dag.test(
                        execution_date=datetime(2024, 1, day, tzinfo=timezone.utc)
                    )
                    value = run.get_task_instance("fit").xcom_pull(
                        task_ids="fit", key="return_value"
                    )
                    print(f"run {i + 1} · {run.state} · fit = {value}")
                    expect(
                        "run" + str(i + 1),
                        run.state == "success" and value == 5.0,
                        "Проверьте среднее в XCom и статус validate.",
                    )
                except Exception as exc:
                    expect("run" + str(i + 1), False, str(exc)[:240])
        else:
            print(feedback["graph"])
    if kind == "mlflow":
        import mlflow, joblib, math
        from sklearn.datasets import make_classification
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import roc_auc_score
        from sklearn.tree import DecisionTreeClassifier

        client = mlflow.MlflowClient()
        exp = client.get_experiment_by_name("trees")
        runs = client.search_runs([exp.experiment_id], max_results=5) if exp else []
        runs = [r for r in runs if r.info.status == "FINISHED"]
        expect("runs", len(runs) == 3, f"Завершённых экспериментов {len(runs)} из 3.")
        indexed = {r.data.params.get("max_depth"): r for r in runs}
        expect(
            "params",
            set(indexed) == {"2", "4", "8"},
            "Проверьте max_depth для каждого запуска.",
        )
        X, y = make_classification(n_samples=400, n_features=8, random_state=17)
        Xtr, Xv, ytr, yv = train_test_split(X, y, test_size=0.25, random_state=42)
        expected = {}
        good = files = True
        for d in (2, 4, 8):
            model = DecisionTreeClassifier(max_depth=d, random_state=17).fit(Xtr, ytr)
            expected[d] = roc_auc_score(yv, model.predict_proba(Xv)[:, 1])
            r = indexed.get(str(d))
            score = r.data.metrics.get("roc_auc") if r else None
            if score is not None and math.isfinite(score) and 0 <= score <= 1:
                points.append([d, score])
            good &= score is not None and math.isclose(score, expected[d], abs_tol=1e-6)
            try:
                saved = joblib.load(
                    client.download_artifacts(r.info.run_id, "model.joblib")
                )
                files &= (
                    saved.max_depth == d
                    and (saved.predict_proba(Xv) == model.predict_proba(Xv)).all()
                )
            except Exception:
                files = False
        expect("metrics", good, "Проверьте roc_auc по вероятностям на валидации.")
        expect(
            "artifacts",
            files,
            "У каждого запуска нужен свой model.joblib с соответствующим деревом.",
        )
        expect(
            "best",
            scope.get("best_depth") == max(expected, key=expected.get),
            "Сравните валидационные метрики, затем глубину.",
        )
        print("ROC-AUC", points)
    if kind == "http":
        expect(
            "retry",
            request_log == [503, 200],
            f"Последовательность кодов {request_log[:10]}. Ожидается 503, 200.",
        )
        expect("value", scope.get("mean") == 5, "Ожидалось среднее 5.")
    for name, value in feedback.items():
        print(name, value)
    return dict(results=scores, feedback=feedback, points=points)
