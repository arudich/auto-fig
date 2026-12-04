"""Read library-ablation studies for the results page: one record per attempt, plus the reader's notes."""
import json
import re

import defect_marks
from datetime import datetime, timezone
from pathlib import Path

STORE = Path(__file__).resolve().parent / 'evaluation/engineering/library-ablation'
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,80}')
OP = re.compile(r'"op"\s*:\s*"(\w+)"')   # The command the drawer answered with: a whole panel or an edit.


def _study(name):
    if not isinstance(name, str) or not NAME.fullmatch(name) or not (STORE / name / 'runs').is_dir():
        raise ValueError('Unknown study.')
    return STORE / name


def studies():
    return sorted(p.name for p in STORE.iterdir() if (p / 'runs').is_dir())


def _tokens(usage):
    read = lambda key: usage.get(key) or 0
    return dict(input=read('input_tokens') + read('cache_creation_input_tokens') + read('cache_read_input_tokens'),
                output=read('output_tokens'))


def _marks(folder, run):
    """What the machine check found in one exported figure, or None when it was not checked or its PNG is older than the renderer."""
    path = folder / 'figures' / (run + '.marks.json')
    found = json.loads(path.read_text()) if path.exists() else None
    return found if found and not found.get('stale') else None


def study(name):
    folder = _study(name)
    runs = []
    for path in sorted((folder / 'runs').glob('*.json')):
        r = json.loads(path.read_text())
        found, first = _marks(folder, path.stem), _marks(folder, Path(r.get('retryOf') or '').stem)
        runs.append(dict(
            # The check's findings with their boxes on the PNG; for a redraw, what became of each finding of its first draw.
            marks=found and [{k: d[k] for k in ('level', 'kind', 'message', 'box')} for d in found['defects']],
            plateHeight=found and found['height'],
            outcome=defect_marks.outcome(first, found) if found and first else None,
            retryOf=Path(r['retryOf']).stem if r.get('retryOf') else None,
            replyOp=r.get('replyOp') or (OP.search(r.get('rawOutput') or '') or [None, None])[1],
            reported=(r.get('defects') or []) + (r.get('softDefects') or []) if r.get('retryOf') else None,
            # A draw turn keeps the redraw or the first figure. An answer that gave no figure was asked for once more.
            kept=None if r.get('kept') is None else r['kept'] == 'retry', keptReason=r.get('keptReason'),
            lostAttempts=[a['reason'] for a in r.get('attempts', [])],
            run=path.stem, prompt=r['prompt'], domain=r.get('domain'), passage=r['passage'], arm=r['arm'],
            model='claude' if r['model'].startswith('claude') else 'sol', modelId=r['model'], effort=r.get('effort'),
            state=r.get('state'), error=r.get('error'), figure=bool(r.get('commands')),
            rejected=[x['message'] for x in r.get('rejected', [])], replayOf=r.get('replayOf'),
            tokens=_tokens(r.get('usage') or {}), totalMs=r.get('totalMs'), firstTextMs=r.get('firstTextMs'),
            codeChars=r.get('codeChars'), helpers=r.get('helpers', []), costUsd=r.get('costUsd'),
            instructionChars=r.get('instructionChars'), hasPng=(folder / 'figures' / (path.stem + '.png')).exists()))
    notes = folder / 'notes.json'
    return dict(study=name, studies=studies(), runs=runs, glances=glances(name),
                notes=json.loads(notes.read_text()) if notes.exists() else {}, judgments=judgments(name))


def png(name, run):
    if not isinstance(run, str) or not NAME.fullmatch(run):
        raise ValueError('Unknown run.')
    return (_study(name) / 'figures' / (run + '.png')).read_bytes()


def judgments(name):
    path = _study(name) / 'judgments.jsonl'
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def judge(name, prompt, choice, note):
    """Append the reader's own words about one prompt's figures. Earlier entries are kept."""
    folder = _study(name)
    known = {json.loads(p.read_text())['prompt'] for p in (folder / 'runs').glob('*.json')}
    runs = {p.stem for p in (folder / 'runs').glob('*.json')}
    if prompt not in known or choice not in runs | {'', 'none'}:
        raise ValueError('Unknown prompt or figure.')
    if not isinstance(note, str) or len(note) > 4000 or not (choice or note.strip()):
        raise ValueError('Choose a figure or write a note of at most 4000 characters.')
    entry = dict(prompt=prompt, choice=choice, note=note.strip(), created=datetime.now(timezone.utc).isoformat())
    with (folder / 'judgments.jsonl').open('a') as file:
        file.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return entry


GLANCE = {1: 'Would not read', 2: '', 3: '', 4: '', 5: 'Want to read'}


def _glance_log(name):
    path = _study(name) / 'glances.jsonl'
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def glances(name):
    """The reader's latest glance score and note for each figure. Earlier entries stay in the log."""
    return {entry['run']: dict(score=entry['score'], note=entry.get('note', '')) for entry in _glance_log(name)}


def glance_deck(name):
    """Figures the reader has not scored yet: each first draw, or its offline replay when the draw was rejected.

    For a draw turn with an automatic redraw, only the figure the turn ended with.

    The page shuffles them and hides their source.
    """
    folder, scored = _study(name), glances(name)
    runs = []
    has_png = lambda name: (folder / 'figures' / (name + '.png')).exists()
    records = {path.stem: json.loads(path.read_text()) for path in sorted((folder / 'runs').glob('*.json'))}
    # A draw turn ends with one figure: the redraw when it was kept, and the first draw when it was not.
    replaced = {Path(r['retryOf']).stem for r in records.values() if r.get('retryOf') and r.get('kept') == 'retry'}
    for stem, record in records.items():
        source = record.get('replayOf')
        # A replay stands in only when the live draw it repeats gave no figure.
        if stem in scored or not has_png(stem) or (source and has_png(Path(source).stem)):
            continue
        if stem in replaced or (record.get('retryOf') and record.get('kept') == 'first'):
            continue
        runs.append(stem)
    return dict(study=name, studies=studies(), runs=runs, scored=len(scored), scale=GLANCE)


def glance(name, run, score, viewed_ms=None, note=''):
    """Record, out of 5, whether a glance at one figure made the reader want to read it, with an optional note."""
    folder = _study(name)
    if not isinstance(run, str) or not NAME.fullmatch(run) or not (folder / 'figures' / (run + '.png')).exists():
        raise ValueError('Unknown figure.')
    if type(score) is not int or score not in GLANCE:
        raise ValueError('Score the glance from 1 to 5.')
    if not isinstance(note, str) or len(note) > 4000:
        raise ValueError('Write a note of at most 4000 characters.')
    entry = dict(run=run, score=score, outOf=5, note=note.strip(), created=datetime.now(timezone.utc).isoformat())
    if type(viewed_ms) in (int, float) and 0 <= viewed_ms < 86400000:
        entry['viewedMs'] = round(viewed_ms)  # Time on screen before the answer; the look itself is not timed.
    with (folder / 'glances.jsonl').open('a') as file:
        file.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return entry
