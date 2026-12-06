import json
import statistics
import time
from pyspark.sql import SparkSession
from shared.settings import PROCESSED, ROOT

def run():
    spark=SparkSession.builder.appName("storage-comparison").getOrCreate()
    results={}
    try:
        for extension in ["csv","parquet"]:
            runs=[]
            for _ in range(5):
                spark.catalog.clearCache()
                frame=(spark.read.option("header",True).option("multiLine",True).option("escape",'"').csv(str(PROCESSED/"catalog.csv"))
                       if extension=="csv" else spark.read.parquet(str(PROCESSED/"catalog.parquet")))
                frame.createOrReplaceTempView("comparison")
                start=time.perf_counter()
                rows=spark.sql("SELECT type,count(*) AS total FROM comparison GROUP BY type").collect()
                runs.append(time.perf_counter()-start)
            results[extension]={"seconds":runs,"mean":statistics.mean(runs),"median":statistics.median(runs),
                                "result":[r.asDict() for r in rows]}
        assert results["csv"]["result"]==results["parquet"]["result"] or sorted(results["csv"]["result"],key=lambda r:r["type"])==sorted(results["parquet"]["result"],key=lambda r:r["type"])
        results["conditions"]={"spark_cache":"cleared per iteration","os_cache":"uncontrolled warm cache",
                               "repetitions":5,"query":"SELECT type,count(*) FROM comparison GROUP BY type",
                               "read_scope":"Same scalar snapshot, multiline CSV and Parquet; planning excluded"}
        destination=ROOT/"evidence/15-performance"
        destination.mkdir(parents=True,exist_ok=True)
        (destination/"storage_queries.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
    finally:
        spark.stop()
if __name__=="__main__":
    run()

