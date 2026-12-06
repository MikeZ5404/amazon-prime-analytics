import argparse
import json
import time
from datetime import datetime, timezone
from pyspark.sql import SparkSession, functions as F, Window
from shared.settings import ROOT, PROCESSED, HDFS, COLUMNS
from etl.src.ingestion import inspect_source
from etl.src.cleaning import clean
from etl.src.validation import valid_condition
from etl.src.loading import publish
from shared.io import atomic_path,write_json

def run(local=False, publish_db=True):
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    metadata = inspect_source()
    spark = (SparkSession.builder.appName("amazon-prime-etl")
             .config("spark.sql.legacy.timeParserPolicy", "CORRECTED")
             .config("spark.sql.shuffle.partitions", "2").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    try:
        source = str(ROOT / "data/raw/amazon_prime_titles.csv") if local else HDFS + "/amazon-prime/raw/amazon_prime_titles.csv"
        raw = spark.read.option("header", True).option("multiLine", True).option("escape", '"').csv(source)
        if raw.columns != COLUMNS:
            raise ValueError(f"Esquema CSV inesperado: {raw.columns}")
        incoming = raw.count()
        extracted = time.perf_counter()
        data = clean(raw, metadata["sha256"])
        data = data.withColumn("_valid", F.coalesce(valid_condition(), F.lit(False)))
        # Deterministic winner for duplicate identifiers, using all source fields.
        order = Window.partitionBy("show_id").orderBy(
            F.sha2(F.concat_ws("|", *[F.coalesce(F.col(c).cast("string"), F.lit("")) for c in COLUMNS]), 256))
        data = data.withColumn("_rank", F.row_number().over(order))
        accepted = data.filter("_valid AND _rank = 1").drop("_valid", "_rank").cache()
        rejected = data.filter("NOT _valid OR _rank > 1")
        count = accepted.count()
        accepted.createOrReplaceTempView("catalog")
        analytics = spark.sql("SELECT type, COUNT(*) AS total FROM catalog GROUP BY type")
        type_counts = [r.asDict() for r in analytics.collect()]
        transformed = time.perf_counter()
        if not local:
            accepted.write.mode("overwrite").parquet(HDFS + "/amazon-prime/processed/catalog")
            rejected.write.mode("overwrite").parquet(HDFS + "/amazon-prime/rejected/catalog")
            analytics.write.mode("overwrite").json(HDFS + "/amazon-prime/analytics/types")
        # Export a scalar equivalent snapshot: arrays are represented in original
        # listed_in/country fields. Both export formats use identical columns.
        export = accepted.drop("genres", "countries").orderBy("show_id").toPandas()
        with atomic_path(PROCESSED / "catalog.csv") as temporary:
            export.to_csv(temporary,index=False)
        with atomic_path(PROCESSED / "catalog.parquet") as temporary:
            export.to_parquet(temporary,index=False)
        parquet_written = time.perf_counter()
        metrics = {
            "started_at": started_utc, "source_sha256": metadata["sha256"],
            "input": incoming, "processed": count, "rejected": incoming-count,
            "extraction_seconds": extracted-started, "transformation_seconds": transformed-extracted,
            "storage_seconds": parquet_written-transformed, "types": type_counts,
            "mode": "local-spark" if local else "spark-cluster-hdfs",
            "csv_bytes": (PROCESSED / "catalog.csv").stat().st_size,
            "parquet_bytes": (PROCESSED / "catalog.parquet").stat().st_size,
        }
        if publish_db:
            publish(accepted.collect(), metrics)
        finished = time.perf_counter()
        metrics.update(total_seconds=finished-started, loading_seconds=finished-transformed,
                       rows_per_second=count/(finished-started), published_postgres=publish_db)
        write_json(PROCESSED / "etl_metrics.json",metrics)
        evidence = ROOT / "evidence/04-spark-etl"
        evidence.mkdir(parents=True, exist_ok=True)
        write_json(evidence / "metrics.json",metrics)
        print(json.dumps(metrics))
        return metrics
    finally:
        spark.stop()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--no-db", action="store_true")
    args = parser.parse_args()
    run(args.local, not args.no_db)

