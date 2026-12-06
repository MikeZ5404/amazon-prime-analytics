import os
import json
import pytest
import requests
from shared.settings import PROCESSED, DATABASE_URL
pytestmark=pytest.mark.integration
if os.getenv("RUN_INTEGRATION")!="1":
    pytest.skip("Set RUN_INTEGRATION=1 after starting real services",allow_module_level=True)

def test_postgres_matches_spark():
    from scripts.validation.check_publication import check
    check()

def test_equivalent_parquet_csv():
    import pandas as pd
    a=pd.read_csv(PROCESSED/"catalog.csv")
    b=pd.read_parquet(PROCESSED/"catalog.parquet")
    assert set(a.show_id)==set(b.show_id)
    assert len(a)==len(b)
    assert not b.show_id.duplicated().any()

def test_api_prediction():
    base=os.getenv("API_URL","http://localhost:8000")
    health=requests.get(base+"/health",timeout=10)
    assert health.json()["ready"] is True
    response=requests.post(base+"/api/v1/predict",json={"type":"Movie","release_year":2020,
        "listed_in":"Drama","description":"A family reunites after a long journey across the country."},timeout=30)
    assert response.status_code==200
    assert abs(sum(response.json()["probabilities"].values())-1)<1e-6

def test_live_catalog_filters():
    base=os.getenv("API_URL","http://localhost:8000")
    response=requests.get(base+"/api/v1/contents",params={"type":"TV Show","page_size":10},timeout=15)
    assert response.status_code==200
    assert all(r["type"]=="TV Show" for r in response.json()["items"])

