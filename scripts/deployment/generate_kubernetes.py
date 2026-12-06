"""Generate staged local Minikube manifests from the canonical Compose topology."""
import re
from pathlib import Path
import yaml
from shared.settings import ROOT

PORTS={"postgres":[5432],"backend":[8000],"frontend":[80],"mlflow":[5000],"namenode":[9000,9870],
       "datanode":[9864,9866,9867],"spark-master":[7077,8080],"spark-worker":[8081],
       "metastore":[9083],"hiveserver2":[10000,10002],"airflow-webserver":[8080],"etl":[7078,7079],"airflow-scheduler":[7078,7079]}
PVC={"postgres-data":"2Gi","namenode-data":"1Gi","datanode-data":"2Gi","mlartifacts":"1Gi","airflow-logs":"1Gi",
     "processed-data":"1Gi","model-data":"1Gi"}
STAGES={"core":["postgres","backend","frontend"],"data":["namenode","datanode","spark-master","spark-worker"],
        "hive":["metastore","hiveserver2"],"ml":["mlflow"],"airflow":["airflow-init","airflow-scheduler","airflow-webserver"],
        "tasks":["etl","training"]}
SECRETS=["CATALOG_PASSWORD","AIRFLOW_DB_PASSWORD","MLFLOW_DB_PASSWORD","HIVE_DB_PASSWORD","AIRFLOW_SECRET_KEY","AIRFLOW_ADMIN_PASSWORD"]

def generate():
    compose=yaml.safe_load((ROOT/"docker-compose.yml").read_text(encoding="utf-8"))
    output=ROOT/"kubernetes"
    output.mkdir(exist_ok=True)
    base=[{"apiVersion":"v1","kind":"Namespace","metadata":{"name":"prime-analytics"}}]
    for name,size in PVC.items():
        base.append({"apiVersion":"v1","kind":"PersistentVolumeClaim","metadata":{"name":name,"namespace":"prime-analytics"},
                     "spec":{"accessModes":["ReadWriteOnce"],"resources":{"requests":{"storage":size}}}})
    (output/"base.yaml").write_text(yaml.safe_dump_all(base,sort_keys=False),encoding="utf-8")
    for stage,names in STAGES.items():
        documents=[]
        for name in names:
            service=compose["services"][name]
            env=[{"name":key,"valueFrom":{"secretKeyRef":{"name":"prime-secrets","key":key}}} for key in SECRETS]
            for key,value in service.get("environment",{}).items():
                if key in SECRETS:
                    continue
                text=re.sub(r"\$\{([A-Z_]+)(?::[^}]*)?\}",lambda m:"$("+m[1]+")",str(value))
                env.append({"name":key,"value":text})
            if name in ["spark-master","spark-worker"]:
                env.extend([{"name":key,"valueFrom":{"fieldRef":{"fieldPath":"status.podIP"}}} for key in ["POD_IP","SPARK_LOCAL_IP"]])
            mounts=[]
            volumes=[]
            for index,mount in enumerate(service.get("volumes",[])):
                parts=mount.split(":")
                source,target=parts[:2]
                volume_name="mount-"+str(index)
                claim={"./data":"processed-data","./machine-learning/artifacts":"model-data"}.get(source,source)
                host_source="evidence/13-kubernetes/runtime" if source=="./evidence" else source.removeprefix("./")
                volumes.append({"name":volume_name,**({"persistentVolumeClaim":{"claimName":claim}} if claim in PVC else
                    {"hostPath":{"path":"/project/"+host_source,"type":"Directory"}})})
                mounts.append({"name":volume_name,"mountPath":target,"readOnly":len(parts)>2 and parts[2]=="ro"})
            memory=service.get("mem_limit","512m").replace("m","Mi")
            container={"name":name,"image":service["image"],"imagePullPolicy":"IfNotPresent","env":env,
                       "resources":{"requests":{"cpu":"100m","memory":"128Mi"},"limits":{"cpu":"2","memory":memory}}}
            if mounts:
                container["volumeMounts"]=mounts
            if "command" in service:
                command=service["command"]
                command=[command] if isinstance(command,str) else command
                if name.startswith("airflow"):
                    container["args"]=[part.replace("$$","$") for part in command]
                else:
                    container["command"]=[part.replace("$$","$") for part in command]
                if name=="spark-master":
                    container["command"]=["$(POD_IP)" if part=="spark-master" else part for part in container["command"]]
                if name=="etl":
                    container["command"][-1:-1]=["--conf","spark.driver.port=7078","--conf","spark.blockManager.port=7079","--conf","spark.driver.bindAddress=0.0.0.0"]
            if name=="postgres":
                container["readinessProbe"]={"exec":{"command":["pg_isready","-U","catalog"]},"initialDelaySeconds":10,"periodSeconds":10}
            elif name=="backend":
                container["readinessProbe"]={"httpGet":{"path":"/ready","port":8000},"initialDelaySeconds":10,"periodSeconds":15}
                container["livenessProbe"]={"httpGet":{"path":"/health","port":8000},"initialDelaySeconds":30,"periodSeconds":20}
            elif name in PORTS and name not in ["etl","airflow-scheduler"]:
                container["readinessProbe"]={"tcpSocket":{"port":PORTS[name][0]},"initialDelaySeconds":20,"periodSeconds":15}
            pod={"containers":[container],"volumes":volumes,"enableServiceLinks":False,"securityContext":{"fsGroup":0}}
            if name=='airflow-scheduler':
                evidence_mount=next(m for m in mounts if m['mountPath']=='/workspace/evidence')
                prepare="from pathlib import Path; root=Path('/workspace/evidence'); names=['','04-spark-etl','05-hive','07-postgresql','09-machine-learning','10-mlflow']; [(p.mkdir(parents=True,exist_ok=True),p.chmod(0o777)) for p in [root/n for n in names]]; print('Shared evidence directories prepared for root and Airflow UID 50000')"
                pod['initContainers']=[{'name':'prepare-evidence','image':service['image'],'imagePullPolicy':'IfNotPresent',
                    'command':['python','-c',prepare],'securityContext':{'runAsUser':0},'volumeMounts':[evidence_mount],
                    'resources':{'requests':{'cpu':'50m','memory':'32Mi'},'limits':{'cpu':'500m','memory':'128Mi'}}}]
            if service.get("user")=="root":
                pod["securityContext"]["runAsUser"]=0
            kind="Job" if stage=="tasks" or name=="airflow-init" else ("StatefulSet" if name in ["postgres","namenode","datanode"] else "Deployment")
            if kind=="Job":
                pod["restartPolicy"]="Never"
                spec={"backoffLimit":1,"activeDeadlineSeconds":1200,"template":{"metadata":{"labels":{"app":name}},"spec":pod}}
            else:
                spec={"replicas":0 if name in ['backend','frontend'] else 1,"selector":{"matchLabels":{"app":name}},
                      "template":{"metadata":{"labels":{"app":name}},"spec":pod}}
                if kind=="StatefulSet":
                    spec["serviceName"]=name
            documents.append({"apiVersion":"batch/v1" if kind=="Job" else "apps/v1","kind":kind,
                              "metadata":{"name":name,"namespace":"prime-analytics"},"spec":spec})
            if name in PORTS:
                documents.append({"apiVersion":"v1","kind":"Service","metadata":{"name":name,"namespace":"prime-analytics"},
                                  "spec":{"selector":{"app":name},"ports":[{"name":"tcp-"+str(p),"port":p,"targetPort":p} for p in PORTS[name]]}})
        (output/(stage+".yaml")).write_text(yaml.safe_dump_all(documents,sort_keys=False),encoding="utf-8")
    print("Generated Kubernetes stages from docker-compose.yml")

if __name__=="__main__":
    generate()

