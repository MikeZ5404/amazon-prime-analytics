import json
import pandas as pd
from backend.app.model_service import predict
from shared.settings import ROOT, ARTIFACTS, PROCESSED
from shared.io import write_json

def check():
    pointer=json.loads((ARTIFACTS/'published.json').read_text(encoding='utf-8'))
    folder=ARTIFACTS/pointer['version']
    metrics=json.loads((folder/'metrics.json').read_text(encoding='utf-8'))
    partitions=json.loads((folder/'partitions.json').read_text(encoding='utf-8'))
    train,test=set(partitions['train']),set(partitions['test'])
    assert not train.intersection(test)
    assert len(train)==metrics['train_rows'] and len(test)==metrics['test_rows']
    assert len(train|test)==metrics['eligible']
    data=pd.read_parquet(PROCESSED/'catalog.parquet').set_index('show_id')
    assert train|test <= set(data.index)
    def identities(ids):
        part=data.loc[sorted(ids)]
        title=(part.title.fillna('').str.lower().str.replace(r'[^a-z0-9]+','',regex=True)
               +'|'+part.release_year.astype(str))
        text=part.description.fillna('').str.lower().str.replace(r'[^a-z0-9]+','',regex=True)
        return set(title),set(text[text.str.len()>=40])
    left,right=identities(train),identities(test)
    assert not left[0]&right[0] and not left[1]&right[1]
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location('training',ROOT/'machine-learning/src/train.py')
    training=module_from_spec(spec);spec.loader.exec_module(training)
    assert training.FEATURES==['description','listed_in','type','release_year']
    result=predict({"description":"A family travels across the world on an adventure.",
                    "listed_in":"Drama, Adventure","type":"Movie","release_year":2020})
    assert abs(sum(result["probabilities"].values())-1)<1e-6
    write_json(ROOT/'evidence/09-machine-learning/split-verification.json',{
        'version':pointer['version'],'train_rows':len(train),'test_rows':len(test),
        'overlap_ids':0,'overlap_title_year':0,'overlap_long_descriptions':0,
        'features':training.FEATURES,'target':'rating','passed':True})
    print(result)
if __name__ == "__main__":
    check()

