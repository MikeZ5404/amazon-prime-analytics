import json
import os
import time
from pathlib import Path
from shared.settings import ROOT
from shared.io import write_json

def run():
    from pyhive import hive
    from thrift.transport.TTransport import TTransportException
    started=time.perf_counter()
    deadline=time.monotonic()+240
    while True:
        try:
            connection=hive.Connection(host=os.getenv("HIVE_HOST","hiveserver2"),port=10000,
                                       username="root",auth="NOSASL")
            break
        except (TTransportException,OSError):
            if time.monotonic()>=deadline:
                raise
            print('Hive is not queryable yet; retrying connection in 5 seconds',flush=True)
            time.sleep(5)
    cursor=connection.cursor()
    results=[]
    try:
        sql=(ROOT/"infrastructure/hive/queries/catalog.sql").read_text(encoding="utf-8")
        sql="\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
        for statement in sql.split(";"):
            if not statement.strip():
                continue
            t=time.perf_counter()
            cursor.execute(statement)
            rows=cursor.fetchall() if cursor.description else []
            results.append({"sql":statement.strip(),"seconds":time.perf_counter()-t,"rows":rows})
    finally:
        cursor.close()
        connection.close()
    directory=ROOT/"evidence/05-hive"
    directory.mkdir(parents=True,exist_ok=True)
    write_json(directory/"results.json",{"seconds":time.perf_counter()-started,"queries":results})
if __name__ == "__main__":
    run()

