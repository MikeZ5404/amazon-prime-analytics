import json
import psycopg
from shared.settings import DATABASE_URL,PROCESSED
def check():
    metrics=json.loads((PROCESSED/"etl_metrics.json").read_text(encoding="utf-8"))
    with psycopg.connect(DATABASE_URL) as connection:
        row=connection.execute("SELECT count(*),count(DISTINCT show_id),count(DISTINCT source_sha256) FROM contents").fetchone()
    assert row==(metrics["processed"],metrics["processed"],1),row
    print(json.dumps({"postgresql_count":row[0],"unique_ids":row[1],"source_versions":row[2]}))
if __name__ == "__main__":
    check()

