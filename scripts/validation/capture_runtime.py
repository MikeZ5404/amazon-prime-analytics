import json
import subprocess
from datetime import datetime, timezone
from shared.settings import ROOT
def capture():
    destination=ROOT/"evidence/02-docker"
    destination.mkdir(parents=True,exist_ok=True)
    ids=subprocess.check_output(['docker','compose','--profile','*','ps','-q'],cwd=ROOT,text=True).split()
    for name,args in [("containers",["compose","--profile","*","ps","--format","json"]),
                      ("stats",["stats","--no-stream","--format","{{json .}}",*ids]),
                      ("images",["compose","--profile","*","images"]),
                      ("volumes",["volume","ls","--filter","label=com.docker.compose.project=amazon-prime-analytics"]),
                      ("network",["network","inspect","amazon-prime-analytics_default"])]:
        if name=='stats' and not ids:
            continue
        result=subprocess.run(["docker",*args],cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
        (destination/(name+".log")).write_text(result.stdout+result.stderr,encoding="utf-8")
        if result.returncode:
            print(name,"FAILED",result.returncode)
    (destination/"captured_at.json").write_text(json.dumps({"utc":datetime.now(timezone.utc).isoformat()}),encoding="utf-8")
if __name__=="__main__":
    capture()

