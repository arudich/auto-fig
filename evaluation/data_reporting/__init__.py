"""Pinned data and separate grading references for reporting evaluations."""

from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def cases():
    return json.loads((ROOT / 'cases.json').read_bytes())


def load_case(name):
    """Return the prompt and exact dataset. The caller keeps reference assets separate."""
    case = cases()[name]
    raw = (ROOT / 'data' / f'{name}.json').read_bytes()
    evidence = json.loads((ROOT / 'evidence.json').read_bytes())[name]
    digest = sha256(raw).hexdigest()
    if digest != evidence['dataSha256']:
        raise ValueError(f'The {name} benchmark input changed. Verify the snapshot before running it.')
    return case, json.loads(raw), digest
