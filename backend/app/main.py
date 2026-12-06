import json
import os
from typing import Annotated
import psycopg
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app import repository as db, model_service
from backend.app.schemas import PredictionInput
from shared.settings import PROCESSED

app = FastAPI(title="Amazon Prime Analytics · Prototipo académico",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173,http://localhost:3000").split(","),
                   allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Content-Type"])

@app.exception_handler(psycopg.Error)
async def database_error(request,exception):
    return JSONResponse(status_code=503,content={"detail":"PostgreSQL no disponible o catálogo sin inicializar."})

def filters(q: str | None = Query(None,max_length=200), type: str | None = None, genre: str | None = None,
            year: int | None = Query(None,ge=1888,le=2026), rating: str | None = None, country: str | None = None):
    return db.where(q,type,genre,year,rating,country)

@app.get("/health")
def health():
    try:
        db.query("SELECT 1")
        database = True
        catalog = db.query("SELECT EXISTS(SELECT 1 FROM contents LIMIT 1) AS loaded")[0]["loaded"]
    except psycopg.Error:
        database = False
        catalog = False
    try:
        model_service.load()
        model = True
    except (OSError,ValueError,KeyError):
        model = False
    return {"service":"ok","database":database,"catalog":catalog,"model":model,"ready":database and catalog and model}

@app.get("/ready")
def ready():
    state = health()
    if not state["ready"]:
        raise HTTPException(503,state)
    return state

@app.get("/api/v1/contents")
def contents(f=Depends(filters),page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),
             sort:str=Query("title",pattern="^(title|release_year|type|rating)$"),
             order:str=Query("asc",pattern="^(asc|desc)$")):
    clause,params = f
    count = db.query("SELECT count(*) AS total FROM contents c"+clause,params)[0]["total"]
    items = db.query(f"SELECT c.* FROM contents c{clause} ORDER BY {sort} {order} NULLS LAST, show_id LIMIT %(limit)s OFFSET %(offset)s",
                     dict(params,limit=page_size,offset=(page-1)*page_size))
    return {"items":items,"total":count,"page":page,"page_size":page_size}

@app.get("/api/v1/contents/{show_id}")
def detail(show_id:str):
    rows = db.query("SELECT * FROM contents WHERE show_id=%(id)s",{"id":show_id})
    if not rows:
        raise HTTPException(404,"Contenido no encontrado")
    return rows[0]

@app.get("/api/v1/filters")
def available_filters():
    result = {}
    for name,column,table in [("types","type","contents"),("years","release_year","contents"),
                              ("ratings","rating","contents"),("genres","name","genres"),("countries","name","countries")]:
        result[name] = [r["value"] for r in db.query(f"SELECT DISTINCT {column} AS value FROM {table} WHERE {column} IS NOT NULL ORDER BY value")]
    return result

@app.get("/api/v1/analytics/summary")
def summary(f=Depends(filters)):
    clause,params = f
    row = db.query("""SELECT count(*) AS total,
        count(*) FILTER(WHERE type='Movie') AS movies,
        count(*) FILTER(WHERE type='TV Show') AS series,
        count(DISTINCT rating) AS ratings FROM contents c"""+clause,params)[0]
    row["genres"] = db.query("SELECT count(DISTINCT g.name) AS total FROM contents c JOIN content_genres g USING(show_id)"+clause,params)[0]["total"]
    return row

@app.get("/api/v1/analytics/duration")
def duration(f=Depends(filters)):
    clause,params = f
    return {"summary":db.query("""SELECT avg(duration_minutes) AS average_minutes,
        min(duration_minutes) AS min_minutes,max(duration_minutes) AS max_minutes,
        count(*) FILTER(WHERE duration_minutes IS NULL AND type='Movie') AS unknown_movies
        FROM contents c"""+clause,params)[0],
        "seasons":db.query("SELECT seasons AS name,count(*) AS total FROM contents c"+clause+
                           (" AND " if clause else " WHERE ")+"type='TV Show' GROUP BY seasons ORDER BY seasons",params)}

@app.get("/api/v1/analytics/{dimension}")
def distribution(dimension:str,f=Depends(filters)):
    clause,params=f
    scalar={"types":"type","years":"release_year","ratings":"rating"}
    if dimension in scalar:
        column=scalar[dimension]
        return db.query(f"SELECT coalesce(c.{column}::text,'Desconocido') AS name,count(*) AS total FROM contents c{clause} GROUP BY c.{column} ORDER BY total DESC,name",params)
    relations={"genres":"content_genres","countries":"content_countries"}
    if dimension in relations:
        return db.query(f"SELECT g.name,count(DISTINCT c.show_id) AS total FROM contents c JOIN {relations[dimension]} g USING(show_id){clause} GROUP BY g.name ORDER BY total DESC,name",params)
    raise HTTPException(404,"Dimensión desconocida")

@app.post("/api/v1/predict")
def predict(payload:PredictionInput):
    try:
        return model_service.predict(payload.model_dump())
    except (OSError,ValueError,KeyError):
        raise HTTPException(503,"No hay un modelo publicado disponible")

@app.get("/api/v1/model/info")
def model_info():
    try:
        result=model_service.load()
        return {k:v for k,v in result["metrics"].items() if k not in ["test","baseline"]}
    except (OSError,ValueError,KeyError):
        raise HTTPException(503,"Modelo no disponible")

@app.get("/api/v1/model/metrics")
def model_metrics():
    try:
        return model_service.load()["metrics"]
    except (OSError,ValueError,KeyError):
        raise HTTPException(503,"Métricas no disponibles")

@app.get("/api/v1/pipeline/status")
def pipeline_status():
    rows=db.query("SELECT id,finished_at,metrics FROM etl_runs ORDER BY id DESC LIMIT 1")
    try:
        metrics=json.loads((PROCESSED/"etl_metrics.json").read_text(encoding="utf-8")) if (PROCESSED/"etl_metrics.json").is_file() else None
    except (OSError,ValueError) as exc:
        raise HTTPException(503,"No se pueden leer las métricas del último ETL") from exc
    return {"last_run":rows[0] if rows else None,"api":health(),"etl":metrics}

