import importlib.util
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from shared.settings import ROOT

def test_text_pipeline_accepts_genres_and_returns_valid_probabilities():
    # This is a unit fixture; it is never used as catalog or training evidence.
    spec=importlib.util.spec_from_file_location("training",ROOT/"machine-learning/src/train.py")
    training=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(training)
    samples=pd.DataFrame({
        "description":["A family travels home","A family discovers a story","A family laughs together",
                       "A family faces danger","A family discovers danger","A family travels alone"],
        "listed_in":["Drama","Drama","Comedy","Drama","Comedy","Drama"],
        "type":["Movie","TV Show","Movie","Movie","TV Show","Movie"],
        "release_year":[2000,2010,2020,2015,2018,2021]})
    model=training.make_pipeline(LogisticRegression(max_iter=100))
    model.fit(samples,["G","G","G","R","R","R"])
    probability=model.predict_proba(samples.iloc[:2])
    assert probability.shape==(2,2)
    assert np.allclose(probability.sum(axis=1),1)
    assert np.isfinite(probability).all()
    vocabulary=model.named_steps["features"].named_transformers_["genres"].vocabulary_
    assert "drama" in vocabulary and "comedy" in vocabulary
