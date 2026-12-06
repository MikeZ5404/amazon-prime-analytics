import json
import os
import statistics
import math
import time
import requests
from shared.settings import ROOT
def run():
    base=os.getenv("API_URL","http://127.0.0.1:8000")
    result={}
    for name,path in [("summary","/api/v1/analytics/summary"),("contents","/api/v1/contents"),("predict","/api/v1/predict")]:
        times=[]
        errors=0
        for _ in range(30):
            start=time.perf_counter()
            response=(requests.post(base+path,json={"type":"Movie","release_year":2020,"listed_in":"Drama",
                       "description":"A family reunites after a long journey across the country."},timeout=30)
                      if name=="predict" else requests.get(base+path,timeout=30))
            times.append((time.perf_counter()-start)*1000)
            errors+=int(response.status_code!=200)
        result[name]={"requests":len(times),"milliseconds":times,"mean_ms":statistics.mean(times),
                      "p95_ms":sorted(times)[math.ceil(.95*len(times))-1],"p95_method":"nearest-rank","errors":errors,"error_rate":errors/len(times)}
    directory=ROOT/"evidence/15-performance"
    result["conditions"]={"base_url":base,"requests_per_endpoint":30,"runtime":os.getenv("RUNTIME_CONTEXT","compose"),"p95_method":"nearest-rank","loopback":"IPv4"}
    directory.mkdir(parents=True,exist_ok=True)
    (directory/"api.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    run()

