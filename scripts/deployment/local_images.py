import json
import subprocess
from datetime import datetime,timezone
from shared.settings import ROOT

def image_signature(payload):
    item=json.loads(payload)[0]
    config=item.get('Config') or {}
    return (item.get('Os'),item.get('Architecture'),item.get('RootFS',{}).get('Layers'),
            {key:config.get(key) or None for key in ['Env','Cmd','Entrypoint','WorkingDir','User','Labels','ExposedPorts','Volumes','Healthcheck']})

def load_into_node(image,profile="prime-analytics"):
    destination=ROOT/"evidence/13-kubernetes"/("image-"+image.split(":")[0].replace("/","-")+".log")
    destination.parent.mkdir(parents=True,exist_ok=True)
    probe=subprocess.run(["docker","exec",profile,"docker","info"],capture_output=True)
    receiver=(["docker","exec","-i",profile,"docker","load"] if probe.returncode==0 else
              ["docker","exec","-i",profile,"ctr","--namespace","k8s.io","images","import","-"])
    if probe.returncode==0:
        local=subprocess.run(["docker","image","inspect",image],capture_output=True,text=True)
        remote=subprocess.run(["docker","exec",profile,"docker","image","inspect",image],capture_output=True,text=True)
        if local.returncode==0 and remote.returncode==0 and image_signature(local.stdout)==image_signature(remote.stdout):
            with destination.open('a',encoding='utf-8') as log:
                log.write('UTC '+datetime.now(timezone.utc).isoformat()+' VERIFIED: same filesystem layers and runtime configuration\n')
            print("IMAGE ALREADY VERIFIED",image,flush=True)
            return
    print("STREAM IMAGE",image,flush=True)
    with destination.open("w",encoding="utf-8") as log:
        log.write("UTC "+datetime.now(timezone.utc).isoformat()+"\nBINARY STREAM: docker image save -> "+repr(receiver)+"\n")
        log.flush()
        producer=subprocess.Popen(["docker","image","save",image],stdout=subprocess.PIPE,stderr=log)
        consumer=subprocess.Popen(receiver,stdin=producer.stdout,stdout=log,stderr=subprocess.STDOUT)
        producer.stdout.close()
        try:
            received=consumer.wait(timeout=1200)
            sent=producer.wait(timeout=30)
        except BaseException:
            consumer.terminate()
            producer.terminate()
            raise
    if received or sent:
        raise RuntimeError(f"Image transfer failed: sender={sent}, receiver={received}; {destination}")
    print("IMPORTED",image,flush=True)

