import os
import sys
from scripts.deployment.workflow import main,run,compose
from shared.settings import ROOT
if __name__=="__main__":
    from scripts.deployment.workflow import wait_http
    wait_http("http://localhost:8000/ready")
    credentials={}
    for line in (ROOT/".env").read_text(encoding="utf-8-sig").splitlines():
        if "=" in line:
            key,value=line.split("=",1)
            credentials[key]=value
    env=dict(os.environ,DATABASE_URL="postgresql://catalog:"+credentials["CATALOG_PASSWORD"]+"@127.0.0.1:5432/catalog",
             RUN_INTEGRATION="1",MLFLOW_TRACKING_URI="http://localhost:5000")
    run([sys.executable,"-m","pytest","tests/integration","-q","--junitxml=evidence/14-testing/integration.xml"],
        "14-testing/integration.log",env=env)
    run([sys.executable,"-m","scripts.validation.benchmark_api"],"15-performance/api.log",env=env)
    compose(["restart","postgres","backend","mlflow"],"02-docker/restart.log")
    from scripts.deployment.workflow import wait_http
    wait_http("http://localhost:8000/ready")
    wait_http("http://localhost:5000/health")
    compose(["run","--rm","--no-deps","etl","python","-m","scripts.validation.check_publication"],"07-postgresql/persistence.log")
    run([sys.executable,"-m","scripts.validation.check_mlflow"],"10-mlflow/recovery.log",env=env)
    run([sys.executable,"-m","scripts.validation.plot_model"],"09-machine-learning/plots.log",env=env)
    run([sys.executable,"-m","scripts.validation.check_model"],"09-machine-learning/split-verification.log",env=env)

