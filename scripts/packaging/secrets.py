"""Prevent exact local secret values from entering reviewable deliverables."""
from shared.settings import ROOT


def local_secrets():
    values=[]
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.startswith('#'):
            key,value=line.split('=',1)
            if any(token in key for token in ['PASSWORD','SECRET','TOKEN']) and len(value.strip())>=12:
                values.append(value.strip().encode('utf-8'))
    return values


def sanitize_evidence():
    secrets=local_secrets()
    changed=[]
    for path in (ROOT/'evidence').rglob('*'):
        if not path.is_file() or path.suffix.lower() not in ['.log','.json','.txt','.xml','.md','.yaml','.yml']:
            continue
        original=path.read_bytes()
        redacted=original
        for value in secrets:
            redacted=redacted.replace(value,b'[REDACTED_LOCAL_SECRET]')
        if redacted!=original:
            path.write_bytes(redacted)
            changed.append(str(path.relative_to(ROOT)))
    return changed
