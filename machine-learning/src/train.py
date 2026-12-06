import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support, f1_score
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from shared.settings import ARTIFACTS, PROCESSED, ROOT, RATINGS
from shared.io import write_json

FEATURES = ["description","listed_in","type","release_year"]
SEED = 42

def make_pipeline(classifier):
    return Pipeline([
        ("features", ColumnTransformer([
            ("description", TfidfVectorizer(max_features=12000, ngram_range=(1,2), min_df=2), "description"),
            ("genres", TfidfVectorizer(), "listed_in"),
            ("type", OneHotEncoder(handle_unknown="ignore"), ["type"]),
            ("year", StandardScaler(), ["release_year"]),
        ])), ("classifier", classifier)])

def evaluate(model, x, y, labels):
    prediction = model.predict(x)
    result = {"accuracy": float(accuracy_score(y, prediction))}
    for average in ["macro", "weighted"]:
        p,r,f,_ = precision_recall_fscore_support(y, prediction, average=average, zero_division=0)
        result.update({f"precision_{average}":float(p), f"recall_{average}":float(r), f"f1_{average}":float(f)})
    result["classification_report"] = classification_report(y, prediction, labels=labels, output_dict=True, zero_division=0)
    result["confusion_matrix"] = confusion_matrix(y,prediction,labels=labels).tolist()
    return result

def train():
    started = time.perf_counter()
    source = PROCESSED / "catalog.parquet"
    if not source.is_file():
        raise FileNotFoundError("Ejecute primero el ETL Spark: falta catalog.parquet")
    data = pd.read_parquet(source)
    total = len(data)
    data = data[data.rating.isin(RATINGS)].copy()
    for column in ["description","listed_in","type"]:
        data[column] = data[column].fillna("").astype(str)
    # Exact and near-equivalent title/year records share a single representative.
    # This prevents alternate show IDs for the same title crossing partitions.
    data["_identity"] = (data.title.fillna("").str.lower().str.replace(r"[^a-z0-9]+","",regex=True)
                         + "|" + data.release_year.astype(str))
    data = data.sort_values("show_id").drop_duplicates("_identity")
    data["_text_identity"] = data.description.str.lower().str.replace(r"[^a-z0-9]+","",regex=True)
    nonempty = data["_text_identity"].str.len() >= 40
    data = pd.concat([data[nonempty].drop_duplicates("_text_identity"),data[~nonempty]]).sort_values("show_id")
    counts = data.rating.value_counts()
    rare = counts[counts < 15].to_dict()
    data = data[data.rating.isin(counts[counts >= 15].index)].copy()
    if data.rating.nunique() < 2:
        raise ValueError("Clases insuficientes después de controlar etiquetas y duplicados")
    train_idx, test_idx = train_test_split(np.arange(len(data)),test_size=.2,
                                           stratify=data.rating,random_state=SEED)
    x = data[FEATURES]
    y = data.rating
    labels = sorted(y.unique())
    folds = StratifiedKFold(n_splits=3,shuffle=True,random_state=SEED)
    # Selection uses only the 80% training partition.
    candidates = {"baseline":make_pipeline(DummyClassifier(strategy="most_frequent")),
                  "logistic_c1":make_pipeline(LogisticRegression(C=1,max_iter=1200,class_weight="balanced",random_state=SEED)),
                  "logistic_c3":make_pipeline(LogisticRegression(C=3,max_iter=1200,class_weight="balanced",random_state=SEED))}
    scores = {}
    tracking = os.getenv("MLFLOW_TRACKING_URI")
    if not tracking:
        tracking = (ROOT / "mlruns").as_uri()
    mlflow.set_tracking_uri(tracking)
    mlflow.set_experiment("amazon-prime-audience")
    code_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    dataset_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    runs = {}
    for name, model in candidates.items():
        with mlflow.start_run(run_name=name) as run:
            candidate_start = time.perf_counter()
            cv = cross_val_score(model,x.iloc[train_idx],y.iloc[train_idx],cv=folds,scoring="f1_macro",n_jobs=1)
            scores[name] = float(cv.mean())
            mlflow.log_params({"algorithm":name,"seed":SEED,"dataset_sha256":dataset_hash,
                               "code_sha256":code_hash,"cv_folds":3,
                               "C":model.named_steps["classifier"].get_params().get("C","n/a")})
            mlflow.log_metrics({"validation_f1_macro":scores[name],"validation_std":float(cv.std()),
                                "training_seconds":time.perf_counter()-candidate_start})
            runs[name] = run.info.run_id
    selected = max(scores,key=scores.get)
    champion = candidates[selected].fit(x.iloc[train_idx],y.iloc[train_idx])
    baseline = candidates["baseline"].fit(x.iloc[train_idx],y.iloc[train_idx])
    final = evaluate(champion,x.iloc[test_idx],y.iloc[test_idx],labels)
    base = evaluate(baseline,x.iloc[test_idx],y.iloc[test_idx],labels)
    # Gate is declared before observing results and uses validation scores only.
    publishable = selected != "baseline" and scores[selected] > scores["baseline"] + .02
    version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    destination = ARTIFACTS / version
    destination.mkdir(parents=True,exist_ok=False)
    joblib.dump(champion,destination / "model.joblib")
    result = {"version":version,"algorithm":selected,"dataset_sha256":dataset_hash,
              "code_sha256":code_hash,"trained_at":datetime.now(timezone.utc).isoformat(),
              "total_catalog":total,"eligible":len(data),"train_rows":len(train_idx),"test_rows":len(test_idx),
              "excluded_rare_classes":rare,"class_distribution":data.rating.value_counts().to_dict(),
              "labels":labels,"validation_f1_macro":scores,"test":final,"baseline":base,
              "publication_gate":{"margin":.02,"passed":publishable},
              "deduplication":"Normalized title/year and identical normalized description >=40 chars",
              "training_seconds":time.perf_counter()-started,"seed":SEED}
    (destination / "metrics.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    partitions = {"train":data.iloc[train_idx].show_id.tolist(),"test":data.iloc[test_idx].show_id.tolist()}
    (destination / "partitions.json").write_text(json.dumps(partitions,indent=2),encoding="utf-8")
    with mlflow.start_run(run_id=runs[selected]):
        mlflow.log_metrics({"test_"+k:v for k,v in final.items() if isinstance(v,float)})
        mlflow.log_artifacts(str(destination))
        info = mlflow.sklearn.log_model(champion,"pipeline",registered_model_name="amazon-prime-audience")
        result["mlflow_model_uri"] = info.model_uri
        if publishable:
            from mlflow.tracking import MlflowClient
            client = MlflowClient()
            versions = client.search_model_versions(f"run_id='{runs[selected]}'")
            if versions:
                result["registry_version"] = versions[-1].version
    (destination / "metrics.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    evidence = ROOT / "evidence/09-machine-learning"
    evidence.mkdir(parents=True,exist_ok=True)
    write_json(evidence/"metrics.json",result)
    if publishable:
        write_json(ARTIFACTS/"published.json",{"version":version,"model_sha256":hashlib.sha256((destination/"model.joblib").read_bytes()).hexdigest()})
    print(json.dumps(result,indent=2))
    return result

if __name__ == "__main__":
    train()

