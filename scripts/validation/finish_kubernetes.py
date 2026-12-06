import json
import time
import re
import shutil
from datetime import datetime,timezone
import requests
from shared.settings import ROOT
from shared.io import write_json
from scripts.validation.check_minikube import kubectl,scale,port_forward
from scripts.validation.check_airflow import credentials
from scripts.deployment.workflow import wait_http

BASE="http://127.0.0.1:8080/api/v1"

def api(method,path,auth,**kwargs):
    response=requests.request(method,BASE+path,auth=auth,timeout=30,**kwargs)
    response.raise_for_status()
    return response.json()

def start_run(dag,auth):
    api("PATCH","/dags/"+dag,auth,json={"is_paused":False})
    identifier="kubernetes__"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    api("POST","/dags/"+dag+"/dagRuns",auth,json={"dag_run_id":identifier,"conf":{}})
    return identifier

def collect(dag,identifier,auth):
    filename=re.sub(r'[^A-Za-z0-9_.-]','_',identifier)
    result=api("GET","/dags/"+dag+"/dagRuns/"+identifier,auth)
    tasks=api("GET","/dags/"+dag+"/dagRuns/"+identifier+"/taskInstances",auth)
    directory=ROOT/"evidence/13-kubernetes/airflow"
    directory.mkdir(parents=True,exist_ok=True)
    write_json(directory/(dag+"-"+filename+".json"),{"run":result,"tasks":tasks})
    for task in tasks["task_instances"]:
        if task.get("try_number",0)>0:
            response=requests.get(BASE+"/dags/"+dag+"/dagRuns/"+identifier+"/taskInstances/"+
                task["task_id"]+"/logs/"+str(task["try_number"]),auth=auth,timeout=60)
            (directory/(filename+"-"+task["task_id"]+".log")).write_text(response.text,encoding="utf-8")
    return result

def wait_run(dag,identifier,auth,stage_data=False):
    deadline=time.monotonic()+1800
    hive_started=False
    training_ready=False
    previous=None
    while time.monotonic()<deadline:
        result=api("GET","/dags/"+dag+"/dagRuns/"+identifier,auth)
        if result["state"]!=previous:
            print(dag,result["state"],flush=True)
            previous=result["state"]
        if stage_data:
            tasks=api("GET","/dags/"+dag+"/dagRuns/"+identifier+"/taskInstances",auth)
            states={t["task_id"]:t["state"] for t in tasks["task_instances"]}
            if states.get("spark_clean_parquet_postgres")=="success" and not hive_started:
                scale("deployment",["spark-master","spark-worker"],0)
                scale("deployment",["metastore","hiveserver2"],1)
                hive_started=True
            if states.get("hive_external_queries")=="success" and not training_ready:
                scale("deployment",["metastore","hiveserver2"],0)
                scale("statefulset",["namenode","datanode"],0)
                scale("deployment",["mlflow"],1)
                training_ready=True
        if result["state"] in ["success","failed"]:
            result=collect(dag,identifier,auth)
            if result["state"]!="success":
                raise RuntimeError("Kubernetes DAG failed: "+dag+" "+identifier)
            return result
        time.sleep(5)
    raise TimeoutError(dag)

def main(resume=False):
    proof=ROOT/"evidence/13-kubernetes/acceptance.json"
    if not proof.is_file():
        raise RuntimeError("Complete the individual Kubernetes component stages first")
    forwarded=[]
    try:
        forwarded.append(port_forward("airflow-webserver",8080,8080))
        wait_http("http://127.0.0.1:8080/health",timeout=180)
        auth=credentials()
        def previous_success(dag,initiated=False):
            threshold=datetime.fromisoformat(json.loads(proof.read_text(encoding='utf-8'))['started_at'])
            for file in sorted((ROOT/'evidence/13-kubernetes/airflow').glob(dag+'-*.json'),reverse=True):
                saved=json.loads(file.read_text(encoding='utf-8'))['run']
                if not saved.get('start_date') or datetime.fromisoformat(saved['start_date'].replace('Z','+00:00'))<threshold:
                    continue
                if initiated and not saved['dag_run_id'].startswith('kubernetes__'):
                    continue
                if saved['state']!='success':
                    continue
                response=requests.get(BASE+'/dags/'+dag+'/dagRuns/'+saved['dag_run_id'],auth=auth,timeout=30)
                if response.status_code==404:
                    continue
                response.raise_for_status()
                if response.json()['state']=='success':
                    return response.json()
            return None
        completed_training=previous_success('amazon_prime_ml_training',initiated=True) if resume else None
        if completed_training:
            results=[completed_training]
            first=results[0]['dag_run_id']
        else:
            first=start_run("amazon_prime_ml_training",auth)
            results=[wait_run("amazon_prime_ml_training",first,auth)]
        completed_etl=previous_success('amazon_prime_etl_pipeline') if resume else None
        if completed_etl:
            results.append(completed_etl)
        else:
            scale('deployment',['metastore','hiveserver2'],0)
            scale("deployment",["mlflow"],0)
            scale("statefulset",["namenode","datanode"],1)
            scale("deployment",["spark-master","spark-worker"],1)
            for name in ["namenode","datanode","spark-master","spark-worker"]:
                kubectl(["wait","--for=condition=ready","pod","-l","app="+name,"--timeout=180s"],name+"-ready-for-dag.log",210)
            kubectl(["exec","statefulset/namenode","--","hdfs","dfsadmin","-safemode","wait"],"safemode-before-dag.log")
            second=start_run("amazon_prime_etl_pipeline",auth)
            results.append(wait_run("amazon_prime_etl_pipeline",second,auth,stage_data=True))
        trigger=api('GET','/dags/amazon_prime_etl_pipeline/dagRuns/'+results[-1]['dag_run_id']+
            '/taskInstances/trigger_training/xcomEntries/trigger_run_id',auth)
        results.append(wait_run('amazon_prime_ml_training',trigger['value'],auth))
        kubectl(['exec','deployment/airflow-scheduler','--','python','-m','scripts.validation.check_mlflow'],'mlflow-recovery.log',180)
        from scripts.deployment.workflow import run
        run(['node','frontend/scripts/capture-services.mjs','airflow'],'13-kubernetes/airflow-browser.log',180)
        scale("deployment",["airflow-scheduler","airflow-webserver"],0)
        scale("deployment",["backend","frontend"],1)
        kubectl(["rollout","status","deployment/backend","--timeout=180s"],"backend-final-ready.log",210)
        forwarded.extend([port_forward("backend",8000,8000),port_forward("frontend",3000,80)])
        wait_http("http://127.0.0.1:8000/ready",timeout=180)
        wait_http("http://127.0.0.1:3000",timeout=180)
        summary=requests.get("http://127.0.0.1:8000/api/v1/analytics/summary",timeout=30)
        summary.raise_for_status()
        response=requests.post("http://127.0.0.1:8000/api/v1/predict",json={
            "type":"Movie","release_year":2020,"listed_in":"Drama",
            "description":"A family reunites after a long journey across the country."},timeout=30)
        response.raise_for_status()
        assert summary.json()["total"]==9668
        assert abs(sum(response.json()["probabilities"].values())-1)<1e-6
        write_json(ROOT/"evidence/13-kubernetes/final-web-acceptance.json",{"summary":summary.json(),"prediction":response.json()})
        previous=json.loads(proof.read_text(encoding="utf-8"))
        from scripts.validation.check_minikube import compose_fingerprints
        assert compose_fingerprints()==previous['compose_files_before'],'Compose files changed during Kubernetes validation'
        previous.update(integral=True,pending=[],airflow_runs=results,compose_files_after=compose_fingerprints(),resource_strategy=
            "4 GiB, one task at a time; Spark, Hive and MLflow are scaled at real task boundaries")
        for source,name in [('04-spark-etl/metrics.json','etl-metrics.json'),('05-hive/results.json','hive-results.json'),
                            ('09-machine-learning/metrics.json','model-metrics.json'),('10-mlflow/recovery.json','mlflow-recovery.json')]:
            shutil.copyfile(ROOT/'evidence/13-kubernetes/runtime'/source,ROOT/'evidence/13-kubernetes'/name)
        write_json(proof,previous)
        kubectl(["get","pods,deployments,statefulsets,services,pvc","-o","wide"],"resources-final.log")
        print("Integral Kubernetes flow verified in stages",flush=True)
    finally:
        for process,output in forwarded:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=20)
            output.close()

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--resume',action='store_true')
    main(parser.parse_args().resume)

