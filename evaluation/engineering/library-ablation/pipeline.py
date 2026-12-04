"""Draw each prompt of STUDY/cases.json once through the review room's own draw turn.

The turn is the one the room runs: a first draw, the machine check, and the automatic redraw when the
check finds a defect. Nothing is replaced; the model is the live one. The review database is the study's own.

Usage: .venv/bin/python evaluation/engineering/library-ablation/pipeline.py STUDY [--shard I/N]
Writes STUDY/turns/ID.json (every event of the turn, with the exact prompts and outputs),
STUDY/runs/ID--first--sol.json (the first draw) and, when the check found a defect,
STUDY/runs/ID--auto--sol.json (the redraw step: its figure, whether it was kept, and why).
"""
import hashlib
import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402
import harness  # noqa: E402
from providers import DEFAULT_MODEL  # noqa: E402

HELPER = re.compile(r'\bfig\.(\w+)\s*\(')
OP = re.compile(r'"op"\s*:\s*"(\w+)"')


def turn(origin, case, ident):
    """Send one draw as the room does and return its events, each with the time it came."""
    payload = dict(provider='direct', model=DEFAULT_MODEL, studio=True, session=ident, reviewRoom=ident,
                   text=case['prompt'], scene=[], recent=[], capture=True)
    request = Request(origin + '/api/turn', json.dumps(payload).encode(),
                      headers={'Origin': origin, 'Content-Type': 'application/json'})
    began, events = time.perf_counter(), []
    with urlopen(request, timeout=400) as response:
        for line in response:
            event = json.loads(line)
            event.pop('svg', None)
            events.append(dict(event, atMs=round((time.perf_counter() - began) * 1000)))
    return events


def written(output, commands):
    return dict(rawOutput=output, replyOp=(OP.search(output) or [None, None])[1], replyChars=len(output),
                codeChars=sum(len(c.get('program') or json.dumps(c)) for c in commands) or len(output),
                helpers=sorted(set(HELPER.findall(output))))


def records(case, events):
    """The first draw and the redraw step of one turn, in the form of the other studies' run records."""
    base = dict(prompt=case['id'], domain=case['domain'], passage=case['prompt'], model=DEFAULT_MODEL, effort='default',
                harnessRevision=harness.revision(), started=datetime.now(timezone.utc).isoformat())
    context = next((e for e in events if e['type'] == 'context'), {})
    cut = next((i for i, e in enumerate(events) if e['type'] == 'retry'), len(events))
    commands = [e['command'] for e in events[:cut] if e['type'] == 'command']
    shown = next((e['atMs'] for e in events[:cut] if e['type'] in ('command', 'rejected')), None)
    last = next((e for e in events if e['type'] == 'record'), {})
    failed = next((e['message'] for e in events if e['type'] == 'error'), None)
    first = dict(base, arm='first', instructionChars=len(context.get('instructions', '')),
                 instructionsSha256=hashlib.sha256(context.get('instructions', '').encode()).hexdigest(),
                 usage=last.get('usage', {}), commands=commands,
                 rejected=[{k: e[k] for k in ('command', 'message')} for e in events[:cut] if e['type'] == 'rejected'],
                 firstTextMs=next((e['atMs'] for e in events if e['type'] == 'modelText'), None),
                 totalMs=shown or events[-1]['atMs'], state='failed' if failed else 'finished',
                 **written(last.get('output', ''), commands))
    if failed:
        first['error'] = failed
    steps = [e for e in events if e['type'] == 'retry']
    if not steps or steps[0].get('state') != 'started':
        return first, None
    end = steps[-1]
    # The turn sends the redrawn figure only when it is kept. The saved answer gives it in both cases.
    redrawn, refused, scene = [], [], [c for c in commands if c.get('op') == 'panel']
    try:
        for event in app.events(iter([end.get('output', '')]), scene=scene, recover_commands=True):
            if event['type'] == 'command':
                redrawn.append(event['command'])
            elif event['type'] == 'rejected':
                refused.append({k: event[k] for k in ('command', 'message')})
    except Exception as error:
        refused.append(dict(command={}, message=str(error) or type(error).__name__))
    auto = dict(base, arm='auto', retryOf=f"{case['id']}--first--sol.json", defects=steps[0]['hard'], softDefects=steps[0]['soft'],
                usage=end.get('usage', {}), commands=redrawn, rejected=refused, kept=end.get('kept'), keptReason=end.get('reason'),
                before=end.get('before'), after=end.get('after'), instructionChars=len(harness.for_turn(end.get('prompt', '{}'))),
                attempts=[dict(reason=e['reason'], usage=e.get('usage', {}), output=e.get('output', ''), atMs=e['atMs'])
                          for e in steps if e.get('state') == 'again'],
                totalMs=end['atMs'] - steps[0]['atMs'], turnMs=events[-1]['atMs'], state=end.get('state'),
                **written(end.get('output', ''), redrawn))
    return first, auto


def main(study, shard=None):
    cases = json.loads((study / 'cases.json').read_text())
    if shard:
        index, count = (int(n) for n in shard.split('/'))
        cases = cases[index::count]
    for folder in ('turns', 'runs'):
        (study / folder).mkdir(exist_ok=True)
    db = study / f"reviews-{(shard or '0').replace('/', '-')}.sqlite"
    with patch.dict(os.environ, {'AUTOFIG_REVIEW_DB': str(db)}), patch('project_exports.sync_reviews'), \
            ThreadingHTTPServer(('127.0.0.1', 0), app.Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        for case in cases:
            out = study / 'turns' / (case['id'] + '.json')
            if out.exists():
                continue
            try:
                events = turn(origin, case, f"{study.name}-{case['id']}-{int(time.time())}")
            except Exception as error:   # The request itself failed. The turn has no events to keep.
                events = [dict(type='error', message=str(error) or type(error).__name__, atMs=0)]
            out.write_text(json.dumps(events, ensure_ascii=False, indent=1))
            first, auto = records(case, events)
            for record in filter(None, (first, auto)):
                (study / 'runs' / f"{case['id']}--{record['arm']}--sol.json").write_text(json.dumps(record, ensure_ascii=False, indent=1))
            print(case['id'], 'first:', len(first['commands']), 'figure,', len(first['rejected']), 'rejected,', first['totalMs'], 'ms',
                  '| redraw:', auto and (auto['kept'], len(auto['attempts']) + 1, 'attempt(s)', auto['totalMs'], 'ms', auto.get('keptReason')), flush=True)
        server.shutdown()


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), sys.argv[sys.argv.index('--shard') + 1] if '--shard' in sys.argv else None)
