import os
import subprocess
import requests
from shared.settings import ROOT
from scripts.deployment.workflow import run
from scripts.deployment.generate_kubernetes import generate
from scripts.deployment.local_images import load_into_node

def main(web_only=False):
    tools=ROOT/".tools"
    binary=tools/"minikube.exe"
    if not binary.exists():
        tools.mkdir(exist_ok=True)
        response=requests.get("https://github.com/kubernetes/minikube/releases/download/v1.35.0/minikube-windows-amd64.exe",timeout=180)
        response.raise_for_status()
        binary.write_bytes(response.content)
    client=tools/"kubectl.exe"
    if not client.exists():
        response=requests.get("https://dl.k8s.io/release/v1.32.0/bin/windows/amd64/kubectl.exe",timeout=180)
        response.raise_for_status()
        client.write_bytes(response.content)
    generate()
    (ROOT/'evidence/13-kubernetes/runtime').mkdir(parents=True,exist_ok=True)
    run(["docker","compose","--profile","*","stop"],"13-kubernetes/compose-stop.log")
    remaining=subprocess.check_output(['docker','compose','--profile','*','ps','-q'],cwd=ROOT,text=True).strip()
    if remaining:
        raise RuntimeError('Compose services are still running; Kubernetes requires their ports to be free')
    run([str(binary),"start","-p","prime-analytics","--driver=docker","--memory=4096","--cpus=2",
         "--kubernetes-version=v1.32.0","--mount","--mount-string="+str(ROOT)+":/project"],
        "13-kubernetes/minikube-start.log",1800)
    existing=subprocess.run([str(client),'--context=prime-analytics','get','namespace','prime-analytics'],capture_output=True)
    if existing.returncode==0:
        for kind in ['deployment','statefulset']:
            run([str(client),'--context=prime-analytics','-n','prime-analytics','scale',kind,'--all','--replicas=0'],
                '13-kubernetes/pause-existing-'+kind+'.log')
    for image in ["prime-backend:1.0.0","prime-frontend:1.0.0","prime-etl:1.0.0","prime-hive:4.0.1","prime-airflow:2.10.5",
                  "postgres:16.8-bookworm","apache/hive:4.0.1","apache/spark:3.5.3-python3"]:
        load_into_node(image)
    def kubectl(args,log):
        run([str(client),"--context=prime-analytics",*args],"13-kubernetes/"+log)
    kubectl(["apply","-f","kubernetes/base.yaml"],"base.log")
    # Secret is sent only to kubectl; never included in the saved manifest/log.
    result=subprocess.run([str(client),"--context=prime-analytics","-n","prime-analytics","create","secret","generic","prime-secrets",
                           "--from-env-file=.env","--dry-run=client","-o","yaml"],cwd=ROOT,capture_output=True)
    if result.returncode:
        raise RuntimeError("Could not prepare Kubernetes secret")
    subprocess.run([str(client),"--context=prime-analytics","apply","-f","-"],input=result.stdout,check=True,capture_output=True)
    kubectl(["apply","-f","kubernetes/core.yaml"],"core.log")
    kubectl(["-n","prime-analytics","rollout","status","statefulset/postgres","--timeout=180s"],"postgres-ready.log")
    # Kubernetes has an independent PostgreSQL PVC: publish the real processed
    # Spark snapshot after the data job, rather than copying a DB volume.
    if not web_only:
        kubectl(["apply","-f","kubernetes/data.yaml"],"data.log")
    kubectl(["-n","prime-analytics","get","pods,deployments,statefulsets,services,pvc","-o","wide"],"resources.log")

if __name__=="__main__":
    main()

