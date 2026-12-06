import json
import uuid
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def atomic_path(target):
    target=Path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    temporary=target.with_name("."+target.name+"."+uuid.uuid4().hex+".tmp")
    try:
        yield temporary
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)

def write_json(target,value):
    with atomic_path(target) as temporary:
        temporary.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=str),encoding="utf-8")

