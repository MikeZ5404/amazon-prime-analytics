from datetime import datetime,timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator

defaults={"owner":"amazon-prime","retries":2,"retry_delay":timedelta(seconds=30),
          "execution_timeout":timedelta(minutes=15)}
with DAG("amazon_prime_etl_pipeline",start_date=datetime(2026,11,25),schedule=None,
         catchup=False,max_active_runs=1,default_args=defaults) as dag:
    validate=BashOperator(task_id="validate_original",bash_command="cd /workspace && python -m etl.src.ingestion")
    ingest=BashOperator(task_id="upload_hdfs",bash_command="cd /workspace && python -m scripts.deployment.webhdfs_ingest")
    etl=BashOperator(task_id="spark_clean_parquet_postgres",bash_command=
        "cd /workspace && spark-submit --master spark://spark-master:7077 --driver-memory 512m --conf spark.driver.host=airflow-scheduler --conf spark.driver.bindAddress=0.0.0.0 --conf spark.driver.port=7078 --conf spark.blockManager.port=7079 --conf spark.blockManager.bindAddress=0.0.0.0 --conf spark.executor.memory=512m etl/src/pipeline.py")
    hive=BashOperator(task_id="hive_external_queries",bash_command="cd /workspace && python -m scripts.validation.hive_queries")
    verify=BashOperator(task_id="validate_publication",bash_command="cd /workspace && python -m scripts.validation.check_publication")
    trigger=TriggerDagRunOperator(task_id="trigger_training",trigger_dag_id="amazon_prime_ml_training",
                                  wait_for_completion=False)
    validate >> ingest >> etl >> hive >> verify >> trigger

