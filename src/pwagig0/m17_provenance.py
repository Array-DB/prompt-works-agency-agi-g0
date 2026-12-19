"""Offline provenance primitives; hashes establish identity, not author independence."""
import json
from hashlib import sha256
from pathlib import Path

def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def task_pin(raw):
    if type(raw) is not bytes or not 0<len(raw)<=100000:
        raise ValueError("invalid task bytes")
    data=json.loads(raw,object_pairs_hook=_unique)
    if (type(data) is not dict or set(data) not in ({"train","test"},{"train","test","name"})
            or ("name" in data and type(data["name"]) is not str)
            or any(type(data[k]) is not list for k in ("train","test"))):
        raise ValueError("invalid task structure")
    # Ignore optional display metadata and presentation order when checking identity.
    def encode(obj):
        return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)
    canonical=encode({key:sorted(data[key],key=encode) for key in ("train","test")}).encode()
    return sha256(raw).hexdigest(),sha256(canonical).hexdigest()

def validate_pins(raw_tasks, excluded=()):
    seen_raw={p[0] for p in excluded}
    seen_canonical={p[1] for p in excluded}
    result=[]
    for raw in raw_tasks:
        pin=task_pin(raw)
        if pin[0] in seen_raw or pin[1] in seen_canonical:
            raise ValueError("overlapping task content")
        seen_raw.add(pin[0])
        seen_canonical.add(pin[1])
        result.append(pin)
    return tuple(result)

def solver_pin(root):
    root=Path(root)
    paths=sorted((root/"src").rglob("*.py"))
    if not paths:
        raise ValueError("missing solver sources")
    # Bind checked-in packaging, protocol and execution configuration as well as code.
    # This is a content pin; the actual interpreter/environment must be attested separately.
    configuration=[root/name for name in ("pyproject.toml","requirements.txt","requirements.lock",
                                           "uv.lock","poetry.lock","docs/M17_HELDOUT_PROTOCOL.md")
                   if (root/name).is_file()]
    configuration.extend(sorted((root/".github/workflows").glob("m17*.yml")))
    records=tuple((p.relative_to(root).as_posix(),sha256(p.read_bytes()).hexdigest())
                  for p in sorted(set(paths+configuration)))
    return sha256(json.dumps(records,separators=(",",":")).encode()).hexdigest(),records
