"""Start the prepared Kubernetes demo without ETL, training or image builds."""
import time
from scripts.deployment.minikube_deploy import main as deploy
from scripts.validation.check_minikube import kubectl,scale,port_forward
from scripts.deployment.workflow import wait_http


def main(check_only=False):
    started=time.monotonic()
    deploy(web_only=True)
    kubectl(['apply','-f','kubernetes/ml.yaml'],'demo-mlflow.log')
    scale('deployment',['backend','frontend'],1)
    forwards=[]
    try:
        for service,local,remote in [('backend',8000,8000),('frontend',3000,80),('mlflow',5000,5000)]:
            forwards.append(port_forward(service,local,remote))
        wait_http('http://127.0.0.1:8000/ready',timeout=240)
        wait_http('http://127.0.0.1:3000')
        wait_http('http://127.0.0.1:5000/health')
        print('Kubernetes: http://127.0.0.1:3000 | API :8000/docs | MLflow :5000',flush=True)
        if check_only:
            from shared.io import write_json
            from shared.settings import ROOT
            write_json(ROOT/'evidence/13-kubernetes/prepared-demo.json',{
                'passed':True,'startup_seconds':time.monotonic()-started,
                'verified':['API ready','frontend','MLflow health'],
                'etl_or_training_executed':False})
            return
        print('Ctrl+C closes port-forwards; StopKubernetes preserves PVC data.',flush=True)
        while all(process.poll() is None for process,_ in forwards):
            time.sleep(2)
    except KeyboardInterrupt:
        print('Port-forwards closed',flush=True)
    finally:
        for process,output in forwards:
            if process.poll() is None:
                process.terminate();process.wait(timeout=20)
            output.close()


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--check-only',action='store_true')
    main(parser.parse_args().check_only)
