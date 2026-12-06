import copy
import shutil
import json
import os
import subprocess
import time
from pathlib import Path
import requests
import yaml
from shared.settings import ROOT
from shared.io import write_json
from scripts.deployment.workflow import run,wait_http
from scripts.deployment.minikube_deploy import main as deploy

CONTEXT="prime-analytics"
NS="prime-analytics"

def kubectl(args,log,timeout=600):
    run([str(ROOT/".tools/kubectl.exe"),"--context="+CONTEXT,"-n",NS,*args],"13-kubernetes/"+log,timeout)

def apply_job(template,name,command,timeout=900):
    job=copy.deepcopy(template)
    job["metadata"]["name"]=name
    job["spec"]["template"]["metadata"]["labels"]={"app":name}
    job["spec"]["template"]["spec"]["containers"][0]["name"]=name
    job["spec"]["template"]["spec"]["containers"][0]["command"]=command
    folder=ROOT/"kubernetes/workloads"
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/(name+".yaml")
    file.write_text(yaml.safe_dump(job,sort_keys=False),encoding="utf-8")
    kubectl(["delete","job",name,"--ignore-not-found=true"],name+"-previous.log")
    kubectl(["apply","-f",str(file)],name+"-apply.log")
    try:
        kubectl(["wait","--for=condition=complete","job/"+name,"--timeout="+str(timeout)+"s"],name+"-completion.log",timeout+30)
    finally:
        kubectl(["logs","job/"+name,"--all-containers=true"],name+"-execution.log")

def scale(kind,names,replicas):
    kubectl(["scale",kind,*names,"--replicas="+str(replicas)],"scale-"+kind+"-"+str(replicas)+"-"+"-".join(names)+".log")

def port_forward(service,local,remote):
    kubectl(["wait","--for=condition=ready","pod","-l","app="+service,"--timeout=240s"],service+"-before-forward.log",270)
    directory=ROOT/"evidence/13-kubernetes"
    directory.mkdir(parents=True,exist_ok=True)
    output=(directory/(service+"-forward.log")).open("w",encoding="utf-8")
    process=subprocess.Popen([str(ROOT/".tools/kubectl.exe"),"--context="+CONTEXT,"-n",NS,"port-forward","--address=127.0.0.1","service/"+service,
                              str(local)+":"+str(remote)],cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    time.sleep(1)
    if process.poll() is not None:
        output.close()
        raise RuntimeError('Port-forward failed for '+service+'; check '+str(directory/(service+'-forward.log')))
    return process,output

def compose_fingerprints():
    import hashlib
    paths=['data/processed/catalog.csv','data/processed/catalog.parquet',
           'data/processed/etl_metrics.json','machine-learning/artifacts/published.json']
    return {path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() if (ROOT/path).is_file() else None for path in paths}


def main(resume=False):
    from datetime import datetime,timezone
    proof=ROOT/'evidence/13-kubernetes/acceptance.json'
    before=compose_fingerprints()
    started=datetime.now(timezone.utc).isoformat()
    write_json(proof,{'started_at':started,'context':CONTEXT,'staged':True,'integral':False,
                     'compose_files_before':before,'pending':['component stages','Airflow DAGs','browser']})
    if not resume:
        deploy()
    deployments=json.loads(subprocess.check_output([str(ROOT/'.tools/kubectl.exe'),'--context='+CONTEXT,'-n',NS,'get','deployments','-o','json'],text=True))
    present={item['metadata']['name'] for item in deployments['items']}
    inactive=[name for name in ['backend','frontend','mlflow','airflow-scheduler','airflow-webserver','metastore','hiveserver2'] if name in present]
    if inactive:
        scale('deployment',inactive,0)
    scale("statefulset",["namenode","datanode"],1)
    scale("deployment",["spark-master","spark-worker"],1)
    for name in ["namenode","datanode","spark-master","spark-worker"]:
        kubectl(["wait","--for=condition=ready","pod","-l","app="+name,"--timeout=240s"],name+"-ready.log",270)
    kubectl(["exec","statefulset/namenode","--","hdfs","dfsadmin","-safemode","wait"],"safemode.log")
    documents=list(yaml.safe_load_all((ROOT/"kubernetes/tasks.yaml").read_text(encoding="utf-8")))
    services=ROOT/"kubernetes/workloads/driver-services.yaml"
    services.parent.mkdir(parents=True,exist_ok=True)
    services.write_text(yaml.safe_dump_all([d for d in documents if d.get("kind")=="Service"],sort_keys=False),encoding="utf-8")
    kubectl(["apply","-f",str(services)],"driver-services.log")
    etl=next(d for d in documents if d.get("kind")=="Job" and d["metadata"]["name"]=="etl")
    training=next(d for d in documents if d.get("kind")=="Job" and d["metadata"]["name"]=="training")
    seed=copy.deepcopy(etl)
    pod=seed['spec']['template']['spec']
    for index,source in enumerate(['raw','metadata']):
        pod['volumes'].append({'name':'source-'+source,'hostPath':{'path':'/project/data/'+source,'type':'Directory'}})
        pod['containers'][0]['volumeMounts'].append({'name':'source-'+source,'mountPath':'/source-data/'+source,'readOnly':True})
    apply_job(seed,'seed-data',['python','-m','scripts.deployment.seed_kubernetes_data'])
    apply_job(etl,"ingest",["python","-m","scripts.deployment.webhdfs_ingest"])
    apply_job(etl,"etl",etl['spec']['template']['spec']['containers'][0]['command'])
    kubectl(['exec','statefulset/namenode','--','hdfs','dfs','-ls','-R','/amazon-prime'],'hdfs-files.log')
    scale("deployment",["spark-master","spark-worker"],0)
    kubectl(["apply","-f","kubernetes/hive.yaml"],"hive-apply.log")
    for name in ["metastore","hiveserver2"]:
        kubectl(["wait","--for=condition=ready","pod","-l","app="+name,"--timeout=300s"],name+"-ready.log",330)
    apply_job(etl,"hive-queries",["python","-m","scripts.validation.hive_queries"],1200)
    scale("deployment",["metastore","hiveserver2"],0)
    scale("statefulset",["namenode","datanode"],0)
    kubectl(["apply","-f","kubernetes/ml.yaml"],"ml-apply.log")
    kubectl(["wait","--for=condition=ready","pod","-l","app=mlflow","--timeout=180s"],"mlflow-ready.log",210)
    apply_job(training,"training",training["spec"]["template"]["spec"]["containers"][0]["command"],1200)
    kubectl(['delete','job','airflow-init','--ignore-not-found=true'],'airflow-init-previous.log')
    kubectl(["apply","-f","kubernetes/airflow.yaml"],"airflow-apply.log")
    kubectl(["wait","--for=condition=complete","job/airflow-init","--timeout=300s"],"airflow-init.log",330)
    kubectl(["wait","--for=condition=ready","pod","-l","app=airflow-webserver","--timeout=300s"],"airflow-ready.log",330)
    after=compose_fingerprints()
    if before!=after:
        raise RuntimeError('Kubernetes modified Compose runtime files')
    write_json(proof,{'started_at':started,'context':CONTEXT,'staged':True,'integral':False,
        'isolated_storage':True,'compose_files_before':before,'compose_files_after':after,
        'storage':{'processed':'PVC processed-data','models':'PVC model-data','evidence':'13-kubernetes/runtime'},
        'verified':['PostgreSQL','HDFS','Spark Master/Worker','Parquet','Hive','MLflow','training'],
        'pending':['Airflow DAGs','API/frontend and browser']})
    print("Independent Kubernetes component stages completed",flush=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--resume",action="store_true")
    main(parser.parse_args().resume)

