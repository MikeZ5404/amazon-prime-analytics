"""Verify Kubernetes browser flow, then leave a tested lightweight Compose demo."""
import json
import shutil
import sys
import time
from shared.settings import ROOT
from scripts.deployment.workflow import run,compose,wait_http,main as workflow
from scripts.validation.check_minikube import port_forward


def browser(log):
    run(['npm.cmd','exec','--prefix','frontend','--','playwright','test','--config','frontend/playwright.config.ts'],log,300)


def browser_kubernetes():
    proof=ROOT/'evidence/13-kubernetes/acceptance.json'
    if not proof.is_file() or not json.loads(proof.read_text(encoding='utf-8')).get('integral'):
        raise RuntimeError('Complete current integral Kubernetes validation first')
    forwarded=[]
    try:
        forwarded.extend([port_forward('backend',8000,8000),port_forward('frontend',3000,80)])
        wait_http('http://127.0.0.1:8000/ready')
        wait_http('http://127.0.0.1:3000')
        browser('13-kubernetes/browser.log')
        destination=ROOT/'evidence/13-kubernetes/dashboard'
        destination.mkdir(exist_ok=True)
        for file in (ROOT/'evidence/12-dashboard').glob('*.png'):
            shutil.copyfile(file,destination/file.name)
        shutil.copyfile(ROOT/'evidence/14-testing/playwright.json',ROOT/'evidence/13-kubernetes/playwright.json')
    finally:
        for process,output in forwarded:
            if process.poll() is None:
                process.terminate();process.wait(timeout=20)
            output.close()


def main():
    browser_kubernetes()
    run([str(ROOT/'.tools/minikube.exe'),'stop','-p','prime-analytics'],'13-kubernetes/profile-stop.log',600)
    compose(['run','--rm','--no-deps','etl','python','-m','pytest','etl/tests','-q','--junitxml=evidence/14-testing/spark-unit.xml'],'14-testing/spark-unit.log',300)
    for image in ['prime-backend:1.0.0','prime-etl:1.0.0','prime-airflow:2.10.5']:
        run(['docker','run','--rm','--entrypoint','python',image,'-m','pip','check'],
            '14-testing/pip-check-'+image.split(':')[0]+'.log',180)
    final_checks()


def final_checks():
    run(['npm.cmd','--prefix','frontend','test','--','--reporter=junit','--outputFile=../evidence/14-testing/vitest.xml'],'14-testing/vitest.log',180)
    run(['npm.cmd','--prefix','frontend','run','build'],'14-testing/frontend-build.log',180)
    workflow('web')
    run([sys.executable,'-m','scripts.validation.post_web'],'14-testing/final-integration-controller.log',900)
    run(['node','frontend/scripts/capture-services.mjs'],'10-mlflow/browser-capture.log',180)
    run([sys.executable,'-m','scripts.validation.capture_runtime'],'02-docker/final-capture.log',180)
    print('Final runtime validations completed; Compose demo is running',flush=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--checks-only',action='store_true')
    parser.add_argument('--kubernetes-browser',action='store_true')
    args=parser.parse_args()
    if args.kubernetes_browser:
        browser_kubernetes()
    elif args.checks_only:
        final_checks()
    else:
        main()
