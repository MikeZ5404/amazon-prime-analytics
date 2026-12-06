import hashlib
import json
import threading
import pickle
import re
import joblib
import pandas as pd
from shared.settings import ARTIFACTS

_lock = threading.Lock()
_cache = {}

class ModelUnavailable(ValueError):
    """Missing, inconsistent or unreadable published model artifact."""

def load():
    with _lock:
        try:
            pointer = json.loads((ARTIFACTS / "published.json").read_text(encoding="utf-8"))
            version,expected = pointer["version"],pointer["model_sha256"]
            if not isinstance(version,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}",version):
                raise ValueError("Versión de modelo inválida")
            if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
                raise ValueError("Hash de modelo inválido")
            directory = ARTIFACTS / version
            model_file,metrics_file = directory/"model.joblib",directory/"metrics.json"
            key=(version,expected,model_file.stat().st_mtime_ns,model_file.stat().st_size,metrics_file.stat().st_mtime_ns)
            if _cache.get("key") != key:
                if hashlib.sha256(model_file.read_bytes()).hexdigest() != expected:
                    raise ValueError("Hash del modelo no coincide")
                metrics=json.loads(metrics_file.read_text(encoding="utf-8"))
                if metrics["version"]!=version or not metrics["publication_gate"]["passed"]:
                    raise ValueError("Metadatos o criterio de publicación inconsistentes")
                model=joblib.load(model_file)
                if not callable(getattr(model,"predict",None)):
                    raise ValueError("El artefacto no contiene un clasificador")
                _cache.clear()
                _cache.update(key=key,version=version,model=model,metrics=metrics)
            return {k:v for k,v in _cache.items() if k!="key"}
        except (OSError,ValueError,KeyError,TypeError,EOFError,pickle.UnpicklingError,ImportError,IndexError) as exc:
            raise ModelUnavailable("Modelo publicado ausente, corrupto o incompatible") from exc

def predict(payload):
    loaded = load()
    frame = pd.DataFrame([payload])
    model = loaded["model"]
    result = {"rating":str(model.predict(frame)[0]),"model_version":loaded["version"],
              "notice":"Estimación académica; no constituye una clasificación oficial."}
    if hasattr(model,"predict_proba"):
        result["probabilities"] = {str(k):float(v) for k,v in zip(model.classes_,model.predict_proba(frame)[0])}
    return result

