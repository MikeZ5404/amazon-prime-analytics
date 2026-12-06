"""Read-only publication checks using a temporary Git index when none exists."""
import json
import os
import re
import subprocess
import zipfile
from datetime import datetime,timezone
from shared.settings import ROOT
from shared.io import write_json
from scripts.packaging.secrets import local_secrets


def check():
    env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
    def call(args,**kwargs):
        return subprocess.run(args,cwd=ROOT,env=env,capture_output=True,check=False,**kwargs)
    existing=call(['git','rev-parse','--show-toplevel'])
    tracked=[]
    initialized=existing.returncode==0
    if initialized:
        tracked=call(['git','ls-files','-z']).stdout.decode('utf-8').strip('\0').split('\0')
        command=['git']
    else:
        temporary=ROOT/'.tools/gitignore-check'
        temporary.mkdir(parents=True,exist_ok=True)
        result=call(['git','init','--quiet',str(temporary)])
        if result.returncode:
            raise RuntimeError(result.stderr.decode('utf-8',errors='replace'))
        command=['git','--git-dir='+str(temporary/'.git'),'--work-tree='+str(ROOT)]
    cases={'.env':True,'.env.production':True,'.env.example':False,
        'frontend/node_modules/example.js':True,'frontend/src/main.tsx':False,
        'backend/requirements.lock.txt':False,'kubernetes/core.yaml':False,
        'kubernetes/workloads/etl.yaml':True,'airflow/dags/etl_pipeline_dag.py':False,
        'data/raw/amazon_prime_titles.csv':False,'data/processed/catalog.parquet':False,
        'data/processed/catalog.csv':True,'machine-learning/artifacts/published.json':True,
        'docs/informe/Informe_Amazon_Prime.docx':False,'README.md':False}
    probe=call(command+['check-ignore','--no-index','-v','-z','--non-matching','--stdin'],
               input=('\0'.join(cases)+'\0').encode('utf-8'))
    if probe.returncode not in [0,1]:
        raise RuntimeError(probe.stderr.decode('utf-8',errors='replace'))
    fields=probe.stdout.decode('utf-8').split('\0')
    ignored={fields[i+3]:bool(fields[i+2]) and not fields[i+2].startswith('!') for i in range(0,len(fields)-1,4)}
    assert ignored==cases,(ignored,cases)
    listed=call(command+['ls-files','--others','--exclude-standard','-z'])
    if listed.returncode:
        raise RuntimeError(listed.stderr.decode('utf-8',errors='replace'))
    candidates=sorted(set(tracked+[p for p in listed.stdout.decode('utf-8').split('\0') if p]))
    issues=[];sizes=[]
    secrets=local_secrets()
    private_path=re.compile(rb'(?i)[a-z]:[\\/]+Users[\\/]+[a-z0-9_.-]+')
    private_key=re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')
    for name in candidates:
        path=ROOT/name
        if not path.is_file():
            continue
        size=path.stat().st_size;sizes.append((size,name))
        if size>95*1024*1024:
            issues.append({'file':name,'reason':'file exceeds conservative Git size limit'})
        chunks=[path.read_bytes()]
        if path.suffix in ['.docx','.pptx']:
            with zipfile.ZipFile(path) as archive:
                chunks.extend(archive.read(part) for part in archive.namelist() if part.endswith(('.xml','.rels')))
        for payload in chunks:
            if any(value in payload for value in secrets) or private_key.search(payload):
                issues.append({'file':name,'reason':'local credential or private key detected'});break
            if private_path.search(payload):
                issues.append({'file':name,'reason':'unnecessary absolute Windows user path detected'});break
    result={'checked_at':datetime.now(timezone.utc).isoformat(),'passed':not issues,
            'repository_initialized':initialized,'tracked_files':len(tracked),
            'prospective_files':len(sizes),'prospective_bytes':sum(size for size,_ in sizes),
            'ignore_cases_verified':len(cases),'largest_files':sorted(sizes,reverse=True)[:5],
            'issues':issues,'git_mutations':'none in the project; no commits, branches, remotes or push'}
    write_json(ROOT/'evidence/16-delivery/github-readiness.json',result)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    if issues:
        raise RuntimeError('Publication checks failed; see paths above, without exposing secret values')
    return result


if __name__=='__main__':
    check()
