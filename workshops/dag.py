from datetime import datetime, timezone
from airflow.decorators import dag, task

@dag(dag_id="equipment", start_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
     schedule=None, catchup=False)
def equipment():
    @task
    def load():
        return [2, 4, 9]

    @task
    def fit(values):
        return sum(values)

    @task
    def validate(mean):
        assert mean == 5.0

    load()
    validate(fit([0]))

pipeline = equipment()
