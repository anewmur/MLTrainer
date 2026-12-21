FROM python:3.12-slim-bookworm AS core
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /tmp
RUN mkdir /results && chown 65534:65534 /results
COPY fixture.py stand.py dag.py /opt/trainer/
RUN python -m pip install --no-cache-dir pytest==8.3.5
USER 65534:65534

FROM core AS tabular
USER root
COPY tabular.txt /opt/trainer/
RUN python -m pip install --no-cache-dir -r /opt/trainer/tabular.txt && python -m pip check
USER 65534:65534

FROM tabular AS torch-cpu
USER root
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.7.1 && python -m pip check
USER 65534:65534

FROM core AS airflow
USER root
RUN python -m pip install --no-cache-dir apache-airflow==2.10.5 --constraint https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.12.txt && python -m pip check
ENV AIRFLOW_HOME=/tmp/airflow AIRFLOW__CORE__LOAD_EXAMPLES=False AIRFLOW__CORE__EXECUTOR=SequentialExecutor AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=False AIRFLOW__CORE__UNIT_TEST_MODE=False
USER 65534:65534

FROM tabular AS mlflow
USER root
RUN python -m pip install --no-cache-dir mlflow==3.10.1 && python -m pip check
ENV MLFLOW_ENABLE_TELEMETRY=false DO_NOT_TRACK=1
USER 65534:65534
