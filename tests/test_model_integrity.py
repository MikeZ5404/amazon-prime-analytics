import hashlib
import json
import joblib
import numpy as np
import pytest
from sklearn.dummy import DummyClassifier
from fastapi.testclient import TestClient
from backend.app import model_service,main


@pytest.fixture
def artifact(tmp_path,monkeypatch):
    monkeypatch.setattr(model_service,'ARTIFACTS',tmp_path)
    monkeypatch.setattr(model_service,'_cache',{})
    folder=tmp_path/'test-version';folder.mkdir()
    model=DummyClassifier().fit(np.zeros((2,1)),['G','G'])
    joblib.dump(model,folder/'model.joblib')
    digest=hashlib.sha256((folder/'model.joblib').read_bytes()).hexdigest()
    (tmp_path/'published.json').write_text(json.dumps({'version':'test-version','model_sha256':digest}))
    (folder/'metrics.json').write_text(json.dumps({'version':'test-version','publication_gate':{'passed':True}}))
    return tmp_path,folder


def test_changed_pointer_hash_invalidates_cached_model(artifact):
    root,folder=artifact
    assert model_service.load()['version']=='test-version'
    (root/'published.json').write_text(json.dumps({'version':'test-version','model_sha256':'0'*64}))
    with pytest.raises(model_service.ModelUnavailable):
        model_service.load()


def test_failed_promotion_preserves_the_published_model(artifact,monkeypatch):
    from scripts.deployment import promote_model as promotion
    root,folder=artifact
    monkeypatch.setattr(promotion,'ARTIFACTS',root)
    original=(root/'published.json').read_bytes()
    (folder/'model.joblib').write_bytes(b'broken pickle')
    with pytest.raises(ValueError,match='preserved'):
        promotion.promote('test-version')
    assert (root/'published.json').read_bytes()==original


@pytest.mark.parametrize('damage',['model','metadata','version','gate'])
def test_corrupt_or_unapproved_artifact_makes_api_unavailable(artifact,monkeypatch,damage):
    root,folder=artifact
    if damage=='model':
        (folder/'model.joblib').write_bytes(b'broken pickle')
        digest=hashlib.sha256((folder/'model.joblib').read_bytes()).hexdigest()
        (root/'published.json').write_text(json.dumps({'version':'test-version','model_sha256':digest}))
    elif damage=='metadata':
        (folder/'metrics.json').write_text('{')
    else:
        metrics={'version':'wrong' if damage=='version' else 'test-version','publication_gate':{'passed':damage!='gate'}}
        (folder/'metrics.json').write_text(json.dumps(metrics))
    monkeypatch.setattr(main.db,'query',lambda *_args,**_kwargs:[{'loaded':True}])
    client=TestClient(main.app)
    assert client.get('/ready').status_code==503
    assert client.get('/api/v1/model/info').status_code==503
