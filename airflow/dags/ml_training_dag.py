from datetime import datetime,timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
with DAG("amazon_prime_ml_training",start_date=datetime(2026,11,25),schedule=None,
         catchup=False,max_active_runs=1,default_args={"retries":1,"retry_delay":timedelta(seconds=30),
         "execution_timeout":timedelta(minutes=20)}) as dag:
    check=BashOperator(task_id="check_processed_data",bash_command="test -s /workspace/data/processed/catalog.parquet")
    train=BashOperator(task_id="cross_validate_evaluate_register_publish",bash_command="cd /workspace && python machine-learning/src/train.py")
    verify=BashOperator(task_id="verify_published_inference",bash_command=
        "cd /workspace && python -m scripts.validation.check_model")
    check >> train >> verify

