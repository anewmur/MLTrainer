"""Reference DAG used exclusively on the demonstration stand."""

from airflow.decorators import dag, task
from datetime import datetime, timezone


@dag(
    dag_id="equipment",
    start_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
)
def equipment():
    @task
    def load():
        return [2, 4, 9]

    @task
    def fit(values):
        return sum(values) / len(values)

    @task
    def validate(mean):
        assert mean == 5.0
        print("mean =", mean)

    validate(fit(load()))


pipeline = equipment()
