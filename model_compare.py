"""Redraw reader-approved slides with Sol and Claude from one identical first-draw request.

Each approved revision keeps its room's original question. Both drawers receive the same
instructions and the same input JSON that Review Studio sends for a new figure (compact
mode, plus the pinned dataset for data-reporting rooms). Every attempt, including
failures, is saved with its exact output, resolved commands, usage and timings.
"""
import base64
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import harness
import review_studio
from evaluation import data_reporting
from providers import CLAUDE_MODEL, MODEL as SOL_MODEL, stream_anthropic, stream_http

ROOT = Path(__file__).resolve().parent
STORE = ROOT / 'evaluation/model-comparison'
TIME_LIMIT = 300
EFFORTS = ('low', 'medium', 'high', 'xhigh', 'max')
DEFAULT_EFFORT = 'medium'
ARMS = {'sol': 'ChatGPT · Sol', 'claude': 'Claude'}

APPROVED = """
WITH latest AS (
  SELECT room, revision, value, created,
         ROW_NUMBER() OVER (PARTITION BY room, revision ORDER BY created DESC, rowid DESC) AS rn
  FROM feedback WHERE kind = 'decision')
SELECT l.room, l.revision, l.created AS decided, r.model, r.sha, rm.title, rm.prompt, o.text AS objective
FROM latest l
JOIN revisions r ON r.room = l.room AND r.id = l.revision
JOIN rooms rm ON rm.id = l.room
LEFT JOIN objectives o ON o.room = l.room
WHERE l.rn = 1 AND l.value = 'slide-ready'
ORDER BY l.created"""


# Copied from web/review.js so a retry here sends what Review Studio's retry sends.
LAYOUT_GUIDANCE = ('Preserve the original objective and evidence. Give labels more room in their own blocks, '
                   'use short section headings, and reserve a gutter between adjacent labels.')


def layout_context(rejected):
    """Python form of review.js layoutContextFor: each diagnostic and, while it fits, the rejected source."""
    context = ('The local renderer rejected these commands. Address each diagnostic and return valid replacements. '
               'Keep the original objective, evidence, and already accepted panels.\n')
    for item in rejected[:4]:
        command = item['command']
        context += (str(command.get('id') or 'unidentified') + ' (' + str(command.get('kind') or command.get('op') or 'command')
                    + '): ' + item['message'][:300] + '\n')
        source = json.dumps(command, ensure_ascii=False, separators=(',', ':'))
        if len(context) + len(source) < 10000:
            context += 'Rejected panel source: ' + source + '\n'
    return context


def retry_recent(source, layout_issues):
    """The recent lines of Review Studio's first-draw retry for this failed attempt."""
    rejected = list(source.get('rejected') or []) + list(layout_issues)
    if not rejected and source.get('state') == 'finished' and source.get('commands'):
        raise ValueError('This attempt produced an accepted figure; there is nothing to retry.')
    recent = [LAYOUT_GUIDANCE]
    if rejected:
        recent.append(layout_context(rejected))
    return '\n'.join(recent)[-48000:].split('\n')


def _layout_issues(value):
    if not isinstance(value, list) or len(value) > 8:
        raise ValueError('Expected at most eight layout diagnostics.')
    for item in value:
        if (not isinstance(item, dict) or not isinstance(item.get('command'), dict)
                or not isinstance(item.get('message'), str) or len(item['message']) > 2000):
            raise ValueError('Each layout diagnostic needs its command and message.')
    return value


def _folder(room, revision):
    return STORE / 'runs' / review_studio.token(room) / review_studio.token(revision)


def question(row):
    """The reader's original question: the pinned objective, else the room prompt."""
    return (row['objective'] or row['prompt']).strip()


def approved():
    with review_studio.database() as db:
        rows = [dict(r) for r in db.execute(APPROVED)]
    for row in rows:
        row['question'] = question(row)
        row['dataCase'] = data_reporting.case_for_room(row['room'])
        row['runs'] = {arm: _latest(row['room'], row['revision'], arm) for arm in ARMS}
        row['judgment'] = (judgments(row['room'], row['revision']) or [None])[-1]
    return rows


def find(room, revision):
    room, revision = review_studio.token(room), review_studio.token(revision)
    with review_studio.database() as db:
        row = db.execute('SELECT * FROM (' + APPROVED + ') WHERE room = ? AND revision = ?',
                         (room, revision)).fetchone()
    if not row:
        raise ValueError('That revision is not currently marked slide-ready.')
    return dict(row)


def request(row, recent=()):
    """The exact (input, instructions) pair a fresh Review Studio draw, or its retry, would send."""
    text = question(row)
    case = data_reporting.case_for_room(row['room'])
    if case:
        spec, dataset, _, _ = data_reporting.review_case(case)
        context = data_reporting.drawer_context(spec, dataset, list(recent), [], spec['prompt'], spec['prompt'])
    else:
        dataset = None
        context = harness.input_context(list(recent), [], text, text, compact=True)
    return context, harness.for_turn(context), dataset


def _content_file(kind, text, suffix):
    digest = hashlib.sha256(text.encode()).hexdigest()
    path = STORE / kind / (digest + suffix)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return digest


def strip_fences(chunks, note):
    """Remove Markdown code-fence lines around JSON. Applied identically to both drawers."""
    pending = ''
    for chunk in chunks:
        pending += chunk
        lines = pending.split('\n')
        pending = lines.pop()
        out = []
        for line in lines:
            if re.fullmatch(r'\s*```[A-Za-z]*\s*', line):
                note['fencesStripped'] = True
            else:
                out.append(line + '\n')
        # Hold back a possible partial fence; release anything that cannot become one.
        if pending and not re.fullmatch(r'\s*(?:`{1,3}[A-Za-z]*)?', pending):
            out.append(pending)
            pending = ''
        if out:
            yield ''.join(out)
    if pending and not re.fullmatch(r'\s*```[A-Za-z]*\s*', pending):
        yield pending
    elif pending.strip():
        note['fencesStripped'] = True


def draw(arm, room, revision, events, *, effort=DEFAULT_EFFORT, claude_model=None, retry_of=None, layout_issues=()):
    """Validate now; return a generator of the studio's drawing events that saves the attempt."""
    if arm not in ARMS:
        raise ValueError('Unknown comparison arm.')
    if effort not in EFFORTS:
        raise ValueError('Unknown effort level.')
    if claude_model is not None and not re.fullmatch(r'claude-[a-z0-9.-]{1,60}', claude_model):
        raise ValueError('Invalid Claude model ID.')
    row = find(room, revision)
    recent = []
    if retry_of is not None:
        source = json.loads((_folder(row['room'], row['revision']) / (review_studio.token(retry_of) + '.json')).read_text())
        if source['arm'] != arm:
            raise ValueError('Retry an attempt from the same drawer.')
        recent = retry_recent(source, _layout_issues(list(layout_issues)))
    context, instructions, dataset = request(row, recent)
    model = SOL_MODEL if arm == 'sol' else (claude_model or CLAUDE_MODEL)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    record = dict(schema='autofig.model-comparison.v1', id=f'{arm}-{stamp}', arm=arm, model=model,
                  effort=effort if arm == 'claude' else 'default', room=row['room'], revision=row['revision'],
                  title=row['title'], question=question(row), dataCase=data_reporting.case_for_room(row['room']),
                  harnessRevision=harness.revision(), timeLimitSeconds=TIME_LIMIT,
                  inputSha256=_content_file('inputs', context, '.json'),
                  instructionsSha256=_content_file('instructions', instructions, '.md'),
                  started=datetime.now(timezone.utc).isoformat(), usage={}, commands=[], rejected=[])
    if retry_of is not None:
        record.update(retryOf=retry_of, retryKind='layout guidance', layoutIssues=list(layout_issues), recent=recent)
    return _stream(arm, row, record, context, instructions, dataset, events, model, effort)


def _stream(arm, row, record, context, instructions, dataset, events, model, effort):
    raw = []
    note = {}
    if arm == 'sol':
        chunks = stream_http('direct', context, record['usage'].update, model=model,
                             instructions_override=instructions, time_limit=TIME_LIMIT)
    else:
        chunks = stream_anthropic(context, record['usage'].update, instructions=instructions,
                                  model=model, effort=effort, time_limit=TIME_LIMIT)

    def captured():
        for delta in chunks:
            if 'firstTextMs' not in record:
                record['firstTextMs'] = round((time.perf_counter() - started) * 1000)
            raw.append(delta)
            yield delta

    started = time.perf_counter()
    state = 'interrupted'
    try:
        for event in events(strip_fences(captured(), note), report_progress=True, scene=[],
                            dataset=dataset, recover_commands=True):
            if event['type'] == 'command':
                record['commands'].append(event['command'])
                record.setdefault('firstPanelMs', round((time.perf_counter() - started) * 1000))
            elif event['type'] == 'rejected':
                record['rejected'].append({k: event[k] for k in ('command', 'message')})
            yield event
        state = 'finished'
    except Exception as error:
        state = 'failed'
        record['error'] = str(error) or type(error).__name__
        yield {'type': 'error', 'message': record['error']}
    finally:
        if hasattr(chunks, 'close'):
            chunks.close()
        record.update(state=state, totalMs=round((time.perf_counter() - started) * 1000),
                      rawOutput=''.join(raw), **note)
        folder = _folder(row['room'], row['revision'])
        folder.mkdir(parents=True, exist_ok=True)
        (folder / (record['id'] + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=1))
    yield {'type': 'saved', 'run': summary(record)}


def replay(room, revision, run, events):
    """Render a saved model output again with the current renderer, as a separate attempt.

    The live outcome stays in its own record. The replay keeps the model, effort and raw
    output and adds replayOf and the renderer's harness revision.
    """
    folder = _folder(room, revision)
    source = json.loads((folder / (review_studio.token(run) + '.json')).read_text())
    if source.get('replayOf'):
        raise ValueError('Replay the original live attempt.')
    row = find(room, revision)
    _, _, dataset = request(row)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    record = {k: source[k] for k in ('schema', 'arm', 'model', 'effort', 'room', 'revision', 'title', 'question',
                                     'dataCase', 'inputSha256', 'instructionsSha256', 'rawOutput', 'usage')}
    record.update(id=f"{source['arm']}-{stamp}-replay", replayOf=source['id'], harnessRevision=harness.revision(),
                  started=datetime.now(timezone.utc).isoformat(), commands=[], rejected=[])
    note = {}
    try:
        for event in events(strip_fences(iter([source['rawOutput']]), note), scene=[], dataset=dataset,
                            recover_commands=True):
            if event['type'] == 'command':
                record['commands'].append(event['command'])
            elif event['type'] == 'rejected':
                record['rejected'].append({k: event[k] for k in ('command', 'message')})
        record['state'] = 'finished'
    except Exception as error:
        record.update(state='failed', error=str(error) or type(error).__name__)
    record.update(note)
    (folder / (record['id'] + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=1))
    return summary(record)


def summary(record):
    keep = ('id', 'arm', 'model', 'effort', 'state', 'error', 'firstTextMs', 'firstPanelMs', 'totalMs',
            'usage', 'commands', 'rejected', 'started', 'fencesStripped', 'replayOf', 'retryOf')
    result = {k: record.get(k) for k in keep}
    result['hasPng'] = (_folder(record['room'], record['revision']) / (record['id'] + '.png')).exists()
    return result


def runs(room, revision):
    folder = _folder(room, revision)
    records = [json.loads(p.read_text()) for p in sorted(folder.glob('*.json'))] if folder.is_dir() else []
    return [summary(r) for r in sorted(records, key=lambda r: r['started'])]


def _latest(room, revision, arm):
    found = [r for r in runs(room, revision) if r['arm'] == arm]
    return found[-1] if found else None


def save_png(room, revision, run, encoded):
    folder = _folder(room, revision)
    run = review_studio.token(run)
    if not (folder / (run + '.json')).is_file():
        raise ValueError('Unknown comparison run.')
    image = base64.b64decode(encoded, validate=True)
    review_studio.picture(image)
    (folder / (run + '.png')).write_bytes(image)
    return {'saved': True}


def run_png(room, revision, run):
    path = _folder(room, revision) / (review_studio.token(run) + '.png')
    if not path.is_file():
        raise ValueError('No saved image for this run.')
    return path.read_bytes()


JUDGMENTS = ('approved', 'sol', 'claude', 'tie', 'neither')


def judge(room, revision, choice, note, runs_seen):
    find(room, revision)
    if choice not in JUDGMENTS:
        raise ValueError('Unknown judgment.')
    if not isinstance(note, str) or len(note) > 4000:
        raise ValueError('Notes must be text of up to 4000 characters.')
    if not isinstance(runs_seen, dict) or any(k not in ARMS or not isinstance(v, (str, type(None)))
                                              for k, v in runs_seen.items()):
        raise ValueError('Expected the displayed run IDs.')
    entry = dict(created=datetime.now(timezone.utc).isoformat(), choice=choice, note=note.strip(), runs=runs_seen)
    folder = _folder(room, revision)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / 'judgments.jsonl').open('a') as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return entry


def judgments(room, revision):
    path = _folder(room, revision) / 'judgments.jsonl'
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.is_file() else []
