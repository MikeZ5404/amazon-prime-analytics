"""Execute real project stages; every subprocess keeps its exit code and log."""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import requests
from shared.settings import ROOT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

def run(args,log,timeout=1800,env=None):
    target=ROOT/"evidence"/log
    target.parent.mkdir(parents=True,exist_ok=True)
    print("RUN",args,flush=True)
    with target.open("w",encoding="utf-8") as output:
        output.write("UTC "+datetime.now(timezone.utc).isoformat()+"\nCOMMAND "+repr(args)+"\n")
        output.flush()
        process=subprocess.run(args,cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,timeout=timeout,env=env)
    if process.returncode:
        print(target.read_text(encoding="utf-8",errors="replace")[-8000:],flush=True)
        raise RuntimeError(f"Exit {process.returncode}; log: {target}")
    print("PASS",log,flush=True)

def compose(args,log,timeout=1800):
    run(["docker","compose","--progress","plain",*args],log,timeout)

def wait_http(url,predicate=lambda r:r.status_code==200,timeout=180):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:
            response=requests.get(url,timeout=5)
            if predicate(response):
                return
        except (requests.RequestException,ValueError,KeyError):
            pass
        time.sleep(3)
    raise TimeoutError(url)

def main(stage):
    if stage=="build":
        compose(["--profile","hive","--profile","airflow","build","backend","etl","frontend","metastore","airflow-init"],"02-docker/build.log",3600)
    elif stage=="data":
        compose(['stop','backend','frontend','mlflow','airflow-scheduler','airflow-webserver','metastore','hiveserver2'],'02-docker/data-pause.log')
        compose(["--profile","data","up","-d","postgres","namenode","datanode","spark-master","spark-worker"],"02-docker/data-start.log")
        wait_http("http://localhost:9870/jmx?qry=Hadoop:service=NameNode,name=FSNamesystemState",
                  lambda r:r.json()["beans"][0]["NumLiveDataNodes"]>=1)
        wait_http("http://localhost:8081/json/",
                  lambda r:any(w["state"]=="ALIVE" for w in r.json()["workers"]))
        compose(['exec','-T','namenode','hdfs','dfsadmin','-safemode','wait'],'03-hdfs/safemode.log')
        compose(["run","--rm","--no-deps","etl","python","-m","scripts.deployment.webhdfs_ingest"],"03-hdfs/ingestion.log")
        for index in [1,2]:
            compose(["run","--rm","--no-deps","--use-aliases","etl"],f"04-spark-etl/run-{index}.log")
        for name,args in [("files",["dfs","-ls","-R","/amazon-prime"]),("sizes",["dfs","-du","-h","/amazon-prime"]),
                          ("report",["dfsadmin","-report"])]:
            compose(["exec","-T","namenode","hdfs",*args],f"03-hdfs/{name}.log")
        compose(["run","--rm","--no-deps","etl","python","-m","scripts.validation.check_publication"],"07-postgresql/consistency.log")
        compose(["run","--rm","--no-deps","etl","python","-m","pytest","etl/tests","-q","--junitxml=evidence/14-testing/spark-unit.xml"],"14-testing/spark-unit.log")
        compose(["run","--rm","--no-deps","etl","spark-submit","--master","local[1]","scripts/validation/benchmark_storage.py"],"15-performance/storage.log")
    elif stage=="hive":
        compose(['stop','spark-master','spark-worker'],'02-docker/hive-pause-spark.log')
        compose(["--profile","hive","up","-d","--build","metastore","hiveserver2"],"02-docker/hive-start.log")
        # Beeline retries are explicit, never interpreted as successful queries.
        for attempt in range(12):
            try:
                compose(["exec","-T","hiveserver2","beeline","-u","jdbc:hive2://localhost:10000/;auth=noSasl","-n","root","--force=false","-f","/queries/catalog.sql"],f"05-hive/beeline-{attempt}.log",1200)
                compose(['run','--rm','--no-deps','etl','python','-m','scripts.validation.hive_queries'],'05-hive/results.log',1200)
                return
            except RuntimeError:
                time.sleep(10)
        raise RuntimeError("Hive did not become queryable")
    elif stage=="train":
        compose(["stop","spark-master","spark-worker","metastore","hiveserver2","namenode","datanode"],"02-docker/pause-compute.log")
        compose(["--profile","ml","up","-d","mlflow"],"10-mlflow/start.log")
        wait_http("http://localhost:5000/health")
        compose(["run","--rm","--no-deps","training"],"09-machine-learning/training.log")
        compose(["run","--rm","--no-deps","training","python","-m","scripts.validation.check_model"],"09-machine-learning/inference.log")
    elif stage=="web":
        compose(['stop','airflow-scheduler','airflow-webserver','namenode','datanode','spark-master','spark-worker','metastore','hiveserver2'],'02-docker/web-pause-compute.log')
        compose(['--profile','ml','up','-d','postgres','mlflow'],'10-mlflow/web-start.log')
        compose(["up","-d","--build","backend","frontend"],"02-docker/web-start.log")
        wait_http("http://localhost:8000/ready")
        wait_http("http://localhost:3000")
        for path in ["health","api/v1/analytics/summary","api/v1/contents","api/v1/filters",
                     "api/v1/analytics/types","api/v1/analytics/years","api/v1/analytics/genres",
                     "api/v1/analytics/countries","api/v1/analytics/ratings","api/v1/analytics/duration",
                     "api/v1/model/info","api/v1/model/metrics","api/v1/pipeline/status","openapi.json"]:
            response=requests.get("http://localhost:8000/"+path,timeout=30)
            response.raise_for_status()
            destination=ROOT/"evidence/11-fastapi"/(path.replace("/","_")+".json")
            destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_text(json.dumps(response.json(),indent=2),encoding="utf-8")
        prediction=requests.post('http://127.0.0.1:8000/api/v1/predict',json={
            'type':'Movie','release_year':2020,'listed_in':'Drama, Comedy',
            'description':'A family reunites after a long journey across the country.'},timeout=30)
        prediction.raise_for_status()
        from shared.io import write_json
        write_json(ROOT/'evidence/11-fastapi/prediction.json',prediction.json())
        run(["npm.cmd","exec","--prefix","frontend","--","playwright","test","--config","frontend/playwright.config.ts"],
            "14-testing/browser.log")
    elif stage=="airflow":
        compose(["--profile","airflow","build","airflow-init"],"08-airflow/build.log",3600)
        from scripts.validation.check_airflow import main as validate_airflow
        validate_airflow()
    else:
        raise ValueError(stage)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["build","data","hive","train","web","airflow"])
    main(parser.parse_args().stage)

