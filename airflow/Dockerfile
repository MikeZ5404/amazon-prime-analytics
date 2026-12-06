FROM apache/airflow:2.10.5-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
USER airflow
COPY airflow/requirements.txt /tmp/project-requirements.txt
COPY airflow/requirements.lock.txt /tmp/airflow-lock.txt
RUN pip install --no-cache-dir apache-airflow==2.10.5 -r /tmp/project-requirements.txt -c /tmp/airflow-lock.txt
RUN pip uninstall -y apache-airflow-providers-google apache-airflow-providers-snowflake
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 PYTHONPATH=/workspace PROJECT_ROOT=/workspace

