import json
import psycopg
from shared.settings import DATABASE_URL, ROOT

def publish(rows, metrics):
    if not DATABASE_URL:
        raise ValueError("Configure DATABASE_URL para publicar el catálogo")
    records=[row.asDict(recursive=True) if hasattr(row,"asDict") else dict(row) for row in rows]
    columns=("show_id","type","title","director","cast","country","date_added","release_year",
             "rating","duration","listed_in","description","duration_minutes","seasons","source_sha256")
    # Replace the complete catalog in one transaction; readers see the previous
    # snapshot until commit. A failed publication never exposes a partial catalog.
    with psycopg.connect(DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute((ROOT / "infrastructure/postgres/init/catalog.sql").read_text(encoding="utf-8"))
            cursor.execute("DELETE FROM content_genres")
            cursor.execute("DELETE FROM content_countries")
            cursor.execute("DELETE FROM contents")
            cursor.execute("DELETE FROM genres")
            cursor.execute("DELETE FROM countries")
            cursor.executemany("""INSERT INTO contents
                    (show_id,type,title,director,cast_members,country,date_added,release_year,
                     rating,duration,listed_in,description,duration_minutes,seasons,source_sha256)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    [[row.get(k) for k in columns] for row in records])
            for table,relation,key in [('genres','content_genres','genres'),('countries','content_countries','countries')]:
                relationships=sorted({(row['show_id'],name) for row in records for name in row[key] if name})
                names=sorted({name for _,name in relationships})
                cursor.executemany(f"INSERT INTO {table}(name) VALUES (%s)",[(name,) for name in names])
                cursor.executemany(f"INSERT INTO {relation}(show_id,name) VALUES (%s,%s)",relationships)
            cursor.execute("SELECT COUNT(*),COUNT(DISTINCT show_id) FROM contents")
            counts = cursor.fetchone()
            if counts != (metrics["processed"], metrics["processed"]):
                raise ValueError(f"Validación PostgreSQL fallida: {counts}")
            cursor.execute("INSERT INTO etl_runs(metrics) VALUES (%s::jsonb)", (json.dumps(metrics),))

