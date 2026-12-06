import json
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from backend.app.main import app
from backend.app.schemas import PredictionInput
from backend.app.repository import where
from etl.src.ingestion import inspect_source
from etl.src.validation import validate_columns
from shared.settings import COLUMNS, RAW

def test_original_schema_and_hash():
    result=inspect_source()
    assert result["columns"]==COLUMNS
    assert result["rows"]>0
    assert len(result["sha256"])==64

def test_missing_columns_rejected():
    with pytest.raises(ValueError,match="rating"):
        validate_columns([c for c in COLUMNS if c!="rating"])

@pytest.mark.parametrize("change",[
    {"release_year":1700},{"type":"Episode"},{"description":"short"},{"rating":"R"},
    {"listed_in":""},{"release_year":2100}])
def test_prediction_rejects_invalid_inputs(change):
    values={"type":"Movie","release_year":2020,"description":"A sufficiently long synopsis.","listed_in":"Drama"}
    with pytest.raises(ValidationError):
        PredictionInput(**dict(values,**change))

def test_query_values_are_parameterized():
    clause,params=where(q="' OR 1=1 --",genre="Drama",country="Bolivia",year=2020)
    assert "' OR 1=1" not in clause
    assert params["q"]=="%' OR 1=1 --%"
    assert "EXISTS" in clause
    assert params["year"]==2020

def test_invalid_prediction_http_422():
    client=TestClient(app)
    response=client.post("/api/v1/predict",json={"type":"Invalid"})
    assert response.status_code==422

def test_sort_injection_rejected_before_database():
    client=TestClient(app)
    response=client.get("/api/v1/contents",params={"sort":"title;DROP TABLE contents"})
    assert response.status_code==422

