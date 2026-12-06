import pytest
from shared.io import atomic_path,write_json

def test_failed_export_preserves_previous_snapshot(tmp_path):
    target=tmp_path/"snapshot.json"
    target.write_text("previous",encoding="utf-8")
    with pytest.raises(RuntimeError):
        with atomic_path(target) as temporary:
            temporary.write_text("incomplete",encoding="utf-8")
            raise RuntimeError("controlled writer failure")
    assert target.read_text(encoding="utf-8")=="previous"
    assert list(tmp_path.iterdir())==[target]

def test_success_replaces_snapshot(tmp_path):
    target=tmp_path/"snapshot.json"
    target.write_text("previous",encoding="utf-8")
    write_json(target,{"published":True})
    assert '"published": true' in target.read_text(encoding="utf-8")

