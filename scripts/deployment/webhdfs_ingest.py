import requests
from shared.settings import RAW, WEBHDFS
from etl.src.ingestion import inspect_source

def ingest():
    inspect_source()
    base=WEBHDFS+"/webhdfs/v1/amazon-prime"
    for name in ["raw","processed","rejected","analytics","metadata"]:
        response=requests.put(base+"/"+name,params={"op":"MKDIRS","user.name":"root"},timeout=30)
        response.raise_for_status()
    response=requests.put(base+"/raw/amazon_prime_titles.csv",
        params={"op":"CREATE","overwrite":"true","user.name":"root"},allow_redirects=False,timeout=30)
    if response.status_code != 307:
        response.raise_for_status()
        raise RuntimeError(f"WebHDFS no redirigió al DataNode: {response.status_code}")
    with RAW.open("rb") as source:
        response=requests.put(response.headers["Location"],data=source,timeout=90)
    response.raise_for_status()
    print("CSV original cargado en HDFS")
if __name__ == "__main__":
    ingest()

