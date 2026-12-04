"""How each figure of a review room was drawn: the first draw, what the machine check found, the redraw, and which was kept.

The room keeps every draw's events (review_studio.studio_draws). This reads them in the form of a study for the
results page, so the reader sees the same outlines and cut-outs there. A figure is exported to a PNG the first
time it is asked for and kept in .local/draw-history.
"""
import hashlib
import json
import re
import tempfile
from pathlib import Path

import defect_marks
import review_studio

CACHE = Path(__file__).resolve().parent / '.local/draw-history'
NAME = re.compile(r'[0-9a-f]{40}')
ARMS = dict(first='First draw', auto='Automatic redraw')


def _figure(commands):
    """The PNG of one drawn figure and what the check finds in it. Returns (name, marks or None)."""
    name = hashlib.sha1(json.dumps(commands, sort_keys=True).encode()).hexdigest()
    picture, noted = CACHE / (name + '.png'), CACHE / (name + '.marks.json')
    if not picture.exists():
        from export_trial import export
        CACHE.mkdir(parents=True, exist_ok=True)
        placement = {}
        with tempfile.TemporaryDirectory() as folder:
            fresh = Path(folder) / 'figure.png'
            export(dict(commands=commands), fresh, placement=placement)
            picture.write_bytes(fresh.read_bytes())
        found = defect_marks.marks(commands[0], placement) if len(commands) == 1 and commands[0].get('kind') == 'vector' else None
        noted.write_text(json.dumps(found))
    return name, json.loads(noted.read_text()) if noted.exists() else None


def _run(name, arm, title, passage, model, commands, **more):
    """One figure, or one answer that gave none, as the results page reads a run."""
    picture, found = (None, None)
    failure = more.pop('rejected', [])
    if commands:
        try:
            picture, found = _figure(commands)
        except Exception as error:   # The figure was drawn in the room. Only this picture of it is missing.
            failure = failure + ['The picture could not be made again: ' + (str(error) or type(error).__name__)]
    return dict(run=name, png=picture, prompt=title, domain='', passage=passage, arm=arm, model='claude' if model.startswith('claude') else 'sol',
                modelId=model, figure=bool(commands), hasPng=bool(picture), rejected=failure, error=None, replayOf=None, helpers=[],
                marks=found and [{k: d[k] for k in ('level', 'kind', 'message', 'box')} for d in found['defects']],
                plateHeight=found and found['height'], found=found, tokens=dict(input=0, output=0), **more)


def study(room):
    """Every revision of ROOM that has a drawing record, oldest first."""
    room = review_studio.token(room)
    with review_studio.database() as db:
        title = db.execute('SELECT title FROM rooms WHERE id=?', (room,)).fetchone()
        if not title:
            raise ValueError('Unknown review room')
        revisions = [dict(r) for r in db.execute('SELECT id,text,model FROM revisions WHERE room=? ORDER BY rowid', (room,))]
        draws = {r['id']: dict(r) for r in db.execute('SELECT id,model,prompt,stream FROM studio_draws WHERE room=?', (room,))}
    runs, unrecorded = [], 0
    for number, revision in enumerate(revisions, 1):
        # The first figure of a room is drawn under the room's own id; a later one under its revision's id.
        draw = draws.get(revision['id']) or (draws.get(room) if number == 1 else None)
        events = json.loads(draw['stream'] or '{}').get('events', []) if draw else []
        if not events:
            unrecorded += 1
            continue
        heading, passage, model = f'Figure {number}', draw['prompt'], draw['model']
        cut = next((i for i, e in enumerate(events) if e['type'] == 'retry'), len(events))
        panels = lambda part: [e['command'] for e in part if e['type'] == 'command' and e['command'].get('op') == 'panel']
        steps = [e for e in events if e['type'] == 'retry']
        end = next((e for e in steps if e.get('state') in ('finished', 'skipped')), None)
        shown = next((e.get('ms') for e in events[:cut] if e['type'] in ('command', 'rejected')), None)
        first = _run(f'{revision["id"]}--first', 'first', heading, passage, model, panels(events[:cut]), totalMs=shown,
                     rejected=[e.get('message', '') for e in events[:cut] if e['type'] == 'rejected'], kept=None)
        runs.append(first)
        if not steps or steps[0].get('state') == 'skipped':
            if steps:
                first['keptReason'] = steps[0].get('reason')
            continue
        redrawn = panels(events[cut:]) or ([end['redrawn']] if end and end.get('redrawn') else [])
        usage = (end or {}).get('usage') or {}
        auto = _run(f'{revision["id"]}--auto', 'auto', heading, passage, model, redrawn, retryOf=first['run'],
                    reported=steps[0].get('hard', []) + steps[0].get('soft', []),
                    kept=bool(end) and end.get('kept') == 'retry', keptReason=(end or {}).get('reason'),
                    lostAttempts=[e.get('reason', '') for e in steps if e.get('state') == 'again'],
                    totalMs=end and end.get('ms') and steps[0].get('ms') and end['ms'] - steps[0]['ms'],
                    rejected=[] if redrawn else [(end or {}).get('reason') or 'The redraw did not finish.'])
        auto['tokens'] = dict(input=usage.get('input_tokens') or 0, output=usage.get('output_tokens') or 0)
        auto['outcome'] = defect_marks.outcome(first['found'], auto['found']) if first['found'] and auto['found'] else None
        runs.append(auto)
    for run in runs:
        run.pop('found')
    notes = dict(title='How Each Figure in This Room Was Drawn', armLabels=ARMS, armOrder=list(ARMS), fixedArms=list(ARMS),
                 question=f'Room: {title[0]}. For each figure: the first draw, what the machine check flagged in it, the automatic redraw, and which of the two was kept.',
                 missingCell='No redraw: the machine check found nothing in the first draw.',
                 limits=([f'{unrecorded} of {len(revisions)} figures in this room have no drawing record. A figure drawn before the room kept records, or changed without a draw, has none.']
                         if unrecorded else []))
    return dict(study=room, history=True, studies=[], runs=runs, glances={}, notes=notes, judgments=[])


def png(name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError('Unknown figure.')
    return (CACHE / (name + '.png')).read_bytes()
