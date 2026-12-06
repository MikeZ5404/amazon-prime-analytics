FROM python:3.11.9-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY etl/requirements.txt /tmp/etl-requirements.txt
COPY requirements.runtime.txt .
COPY etl/requirements.lock.txt /tmp/etl-lock.txt
RUN pip install --no-cache-dir -r /tmp/etl-requirements.txt -r requirements.runtime.txt -c /tmp/etl-lock.txt && ln -s /usr/local/lib/python3.11/site-packages/pyspark /opt/spark
COPY shared shared
COPY etl etl
COPY backend backend
COPY tests tests
COPY pytest.ini .
COPY machine-learning machine-learning
COPY scripts scripts
COPY infrastructure/postgres infrastructure/postgres
COPY infrastructure/hive/queries infrastructure/hive/queries
ENV PROJECT_ROOT=/workspace PYTHONPATH=/workspace JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 SPARK_HOME=/opt/spark PATH=/opt/spark/bin:$PATH
ENTRYPOINT []
CMD ["/opt/spark/bin/spark-submit","--master","spark://spark-master:7077","--conf","spark.driver.host=etl","/workspace/etl/src/pipeline.py"]

