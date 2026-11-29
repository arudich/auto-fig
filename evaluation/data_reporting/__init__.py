"""Pinned data and separate grading references for reporting evaluations."""

from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROOM_PREFIX = 'data-'


def cases():
    return json.loads((ROOT / 'cases.json').read_bytes())


def case_for_room(room):
    if isinstance(room, str) and room.startswith(ROOM_PREFIX):
        name = room[len(ROOM_PREFIX):]
        if name in cases():
            return name
    if isinstance(room, str) and room.startswith('chain-'):
        from refinement_studies import reporting_case
        name = reporting_case(room)
        if name and name in cases():
            return name


def reference_image(name):
    if name not in cases():
        raise ValueError('Unknown data-reporting reference.')
    path = ROOT / 'references' / f'{name}.png'
    expected = json.loads((ROOT / 'evidence.json').read_bytes())[name]['referenceSha256']
    image = path.read_bytes()
    if sha256(image).hexdigest() != expected:
        raise ValueError('The saved reference does not match the pinned benchmark.')
    return image


def review_case(name):
    """The initial draw fixes the data snapshot for the life of the review room."""
    case, dataset, digest = load_case(name)
    record = ROOT / case['initialRun']
    initial = json.loads(record.read_bytes())
    if initial.get('datasetSha256') != digest or initial.get('passage') != case['prompt']:
        raise ValueError('This draft was made from a different reporting prompt or dataset.')
    evidence = json.loads((ROOT / 'evidence.json').read_bytes())[name]
    names = list(cases())
    index = names.index(name)
    metadata = dict(id=name, number=index+1, count=len(names), datasetSha256=digest,
                    referenceSha256=evidence['referenceSha256'], reference=case['reference'],
                    previousRoom=ROOM_PREFIX+names[index-1] if index else None,
                    nextRoom=ROOM_PREFIX+names[index+1] if index+1 < len(names) else None)
    if initial.get('mode') == 'local':
        metadata['draftNote'] = ('Local rendering repair' if initial.get('sourceEdits')
                                 else 'Exact renderer replay')
    return case, dataset, record, metadata


def load_case(name):
    """Return the prompt and exact dataset. The caller keeps reference assets separate."""
    case = cases()[name]
    raw = (ROOT / 'data' / f'{name}.json').read_bytes()
    evidence = json.loads((ROOT / 'evidence.json').read_bytes())[name]
    digest = sha256(raw).hexdigest()
    if digest != evidence['dataSha256']:
        raise ValueError(f'The {name} benchmark input changed. Verify the snapshot before running it.')
    return case, json.loads(raw), digest


def drawer_context(case, dataset, recent, scene, text, objective=None):
    """Share the full data once, even when a revision already carries it."""
    from harness import input_context

    stripped = []
    for panel in scene:
        if isinstance(panel, dict) and isinstance(panel.get('data'), dict) and 'dataset' in panel['data']:
            panel = dict(panel, data={k:v for k,v in panel['data'].items() if k != 'dataset'})
        stripped.append(panel)
    context = json.loads(input_context(recent, stripped, text, objective, compact=True))
    context.update(dataset=dataset, fields=case['fields'],
                   source=case.get('dataSource', 'Generated benchmark measurements'))
    return json.dumps(context, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
