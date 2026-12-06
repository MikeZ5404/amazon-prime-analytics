import argparse
import hashlib
import json
import joblib
import pickle
from backend.app.model_service import load
from shared.settings import ARTIFACTS
from shared.io import write_json

def promote(version):
    if "/" in version or "\\" in version or version.startswith("."):
        raise ValueError("Invalid version")
    directory=ARTIFACTS/version
    metrics=json.loads((directory/"metrics.json").read_text(encoding="utf-8"))
    if not metrics["publication_gate"]["passed"]:
        raise ValueError("Version did not pass the validation publication gate")
    if metrics['version']!=version:
        raise ValueError('Version metadata does not match the requested artifact')
    try:
        candidate=joblib.load(directory/'model.joblib')
        if not callable(getattr(candidate,'predict',None)):
            raise ValueError('Artifact is not a classifier')
    except (OSError,ValueError,KeyError,IndexError,EOFError,pickle.UnpicklingError) as exc:
        raise ValueError('Candidate cannot be loaded; published model was preserved') from exc
    pointer={"version":version,"model_sha256":hashlib.sha256((directory/"model.joblib").read_bytes()).hexdigest()}
    write_json(ARTIFACTS/'published.json',pointer)
    result=load()
    assert result["version"]==version
    print(json.dumps(pointer))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("version")
    promote(parser.parse_args().version)

