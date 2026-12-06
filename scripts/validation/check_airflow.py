import json
import re
import time
from datetime import datetime,timezone
import requests
from shared.settings import ROOT
from scripts.deployment.workflow import compose,wait_http

def check_run(dag,auth,staged=False,identifier=None):
    base="http://127.0.0.1:8080/api/v1"
    if identifier is None:
        response=requests.patch(base+"/dags/"+dag,json={"is_paused":False},auth=auth,timeout=30)
        response.raise_for_status()
        identifier="validation__"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        response=requests.post(base+"/dags/"+dag+"/dagRuns",json={"dag_run_id":identifier,"conf":{}},auth=auth,timeout=30)
        response.raise_for_status()
    prefix=dag+'-'+re.sub(r'[^A-Za-z0-9_.-]','_',identifier)
    directory=ROOT/"evidence/08-airflow"
    directory.mkdir(parents=True,exist_ok=True)
    deadline=time.monotonic()+1800
    previous=None
    hive_started=False
    training_ready=False
    while time.monotonic()<deadline:
        response=requests.get(base+"/dags/"+dag+"/dagRuns/"+identifier,auth=auth,timeout=30)
        response.raise_for_status()
        result=response.json()
        if staged:
            tasks=requests.get(base+"/dags/"+dag+"/dagRuns/"+identifier+"/taskInstances",auth=auth,timeout=30)
            tasks.raise_for_status()
            states={t['task_id']:t['state'] for t in tasks.json()['task_instances']}
            if states.get('spark_clean_parquet_postgres')=='success' and not hive_started:
                compose(['stop','spark-master','spark-worker'],'08-airflow/stage-stop-spark.log')
                compose(['--profile','hive','up','-d','metastore','hiveserver2'],'08-airflow/stage-start-hive.log')
                hive_started=True
            if states.get('hive_external_queries')=='success' and not training_ready:
                compose(['stop','metastore','hiveserver2','namenode','datanode'],'08-airflow/stage-stop-data.log')
                compose(['--profile','ml','up','-d','mlflow'],'08-airflow/stage-start-ml.log')
                training_ready=True
        if result["state"]!=previous:
            print(dag,result["state"],flush=True)
            previous=result["state"]
        if result["state"] in ["success","failed"]:
            (directory/(prefix+".json")).write_text(json.dumps(result,indent=2),encoding="utf-8")
            tasks=requests.get(base+"/dags/"+dag+"/dagRuns/"+identifier+"/taskInstances",auth=auth,timeout=30)
            tasks.raise_for_status()
            task_data=tasks.json()
            (directory/(prefix+"-tasks.json")).write_text(json.dumps(task_data,indent=2),encoding="utf-8")
            for task in task_data.get("task_instances",[]):
                log=requests.get(base+"/dags/"+dag+"/dagRuns/"+identifier+"/taskInstances/"+task["task_id"]+
                                 "/logs/"+str(task.get("try_number",1)),auth=auth,timeout=60)
                (directory/(prefix+"-"+task["task_id"]+".log")).write_text(log.text,encoding="utf-8")
            if result["state"]!="success":
                raise RuntimeError(f"DAG {dag} failed; see task logs")
            return result
        time.sleep(10)
    raise TimeoutError(dag)

def credentials():
    values=dict(line.split("=",1) for line in (ROOT/".env").read_text(encoding="utf-8-sig").splitlines() if "=" in line)
    return ("admin",values["AIRFLOW_ADMIN_PASSWORD"])

def main():
    compose(["stop","backend","frontend","namenode","datanode","spark-master","spark-worker","metastore","hiveserver2"],"08-airflow/pause-web.log")
    compose(['--profile','ml','up','-d','postgres','mlflow'],'08-airflow/start-ml.log')
    wait_http('http://127.0.0.1:5000/health',timeout=180)
    compose(["--profile","airflow","up","-d","airflow-scheduler","airflow-webserver"],"08-airflow/start-control.log",1800)
    wait_http("http://localhost:8080/health",timeout=300)
    compose(["exec","-T","airflow-scheduler","airflow","dags","list"],"08-airflow/dags.log")
    compose(["exec","-T","airflow-scheduler","airflow","dags","list-import-errors","--output","json"],"08-airflow/import-errors.log")
    auth=credentials()
    results=[check_run("amazon_prime_ml_training",auth)]
    compose(['stop','mlflow','metastore','hiveserver2'],'08-airflow/pause-non-data.log')
    compose(["--profile","data","up","-d","namenode","datanode","spark-master","spark-worker"],"08-airflow/start-data.log",600)
    wait_http("http://localhost:9870",timeout=120)
    response=requests.patch("http://localhost:8080/api/v1/dags/amazon_prime_ml_training",json={"is_paused":False},auth=auth,timeout=30)
    response.raise_for_status()
    results.append(check_run("amazon_prime_etl_pipeline",auth,staged=True))
    trigger=requests.get("http://127.0.0.1:8080/api/v1/dags/amazon_prime_etl_pipeline/dagRuns/"+
        results[-1]["dag_run_id"]+"/taskInstances/trigger_training/xcomEntries/trigger_run_id",auth=auth,timeout=30)
    trigger.raise_for_status()
    results.append(check_run("amazon_prime_ml_training",auth,identifier=trigger.json()["value"]))
    (ROOT/"evidence/08-airflow/success.json").write_text(json.dumps({"runs":results},indent=2),encoding="utf-8")
    print("Both DAGs and ETL-triggered training verified",flush=True)

if __name__=="__main__":
    main()

