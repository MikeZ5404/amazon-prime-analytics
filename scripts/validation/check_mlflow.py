import json
import os
from datetime import datetime, timezone
import mlflow.sklearn
import pandas as pd
from backend.app.model_service import load
from shared.settings import ROOT,PROCESSED

def check():
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI","http://localhost:5000"))
    published=load()
    metrics=published["metrics"]
    recovered=mlflow.sklearn.load_model(metrics["mlflow_model_uri"])
    sample=pd.read_parquet(PROCESSED/"catalog.parquet").iloc[:10][["description","listed_in","type","release_year"]].fillna("")
    a=published["model"].predict(sample).tolist()
    b=recovered.predict(sample).tolist()
    assert a==b,(a,b)
    result={"retrieved_at":datetime.now(timezone.utc).isoformat(),"uri":metrics["mlflow_model_uri"],
            "version":published["version"],"samples":len(sample),"same_predictions":True}
    destination=ROOT/"evidence/10-mlflow"
    destination.mkdir(parents=True,exist_ok=True)
    (destination/"recovery.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result))
if __name__=="__main__":
    check()

