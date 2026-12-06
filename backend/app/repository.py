import psycopg
from psycopg.rows import dict_row
from shared.settings import DATABASE_URL

def query(sql, params=None):
    if not DATABASE_URL:
        raise psycopg.OperationalError("Configure DATABASE_URL antes de consultar PostgreSQL")
    with psycopg.connect(DATABASE_URL,connect_timeout=5,row_factory=dict_row) as connection:
        return connection.execute(sql,params or {}).fetchall()

def where(q=None,type=None,genre=None,year=None,rating=None,country=None):
    clauses = []
    params = {}
    if q:
        clauses.append("c.title ILIKE %(q)s")
        params["q"] = "%" + q.replace("\\","\\\\").replace("%","\\%").replace("_","\\_") + "%"
    for key,column,value in [("type","type",type),("year","release_year",year),("rating","rating",rating)]:
        if value is not None and value != "":
            clauses.append(f"c.{column} = %({key})s")
            params[key] = value
    for key,table,value in [("genre","content_genres",genre),("country","content_countries",country)]:
        if value:
            clauses.append(f"EXISTS (SELECT 1 FROM {table} r WHERE r.show_id=c.show_id AND r.name=%({key})s)")
            params[key] = value
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), params

