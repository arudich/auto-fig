"""Draw the same prompts with different library contracts and record cost, latency and code size.

Usage: .venv/bin/python evaluation/engineering/library-ablation/run.py STUDY --prompts id ... [--models claude sol] [--cap 3.0]
Prompts come from STUDY/prompts.json when it exists, otherwise from the engineering bank.
Arms: studio (what Review Studio sends for a new figure), current (the earlier block contract), and any
STUDY/contracts/ARM.md such as core and primitives. Every attempt is saved
under STUDY/runs, including failures. Existing records are kept, so a rerun only fills gaps.
"""
import argparse
import hashlib
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import app  # noqa: E402
import harness  # noqa: E402
from model_compare import strip_fences  # noqa: E402
from providers import CLAUDE_MODEL, DEFAULT_MODEL, stream_anthropic, stream_http  # noqa: E402

RENDER = threading.Lock()
SPEND = threading.Lock()
spent = [0.0]
# Claude Opus 5.5 list prices per million tokens: input, cache write, cache read, output.
PRICE = dict(input_tokens=4.0, cache_creation_input_tokens=5.0, cache_read_input_tokens=0.2, output_tokens=20.0)
HELPER = re.compile(r'\bfig\.(\w+)\s*\(')


def contract(study, arm):
    if arm == 'current':
        return harness.composition_instructions()
    if arm == 'studio':  # What Review Studio sends for a new figure.
        return harness.core_instructions()
    folder = study / 'contracts'
    if (folder / (arm + '.frozen.md')).exists():   # An earlier contract, kept whole for a control draw.
        return (folder / (arm + '.frozen.md')).read_text()
    return '\n\n'.join(((folder / 'head.md').read_text().strip(), (folder / (arm + '.md')).read_text().strip(),
                        harness.plotting_standards())) + '\n'


def cost(usage):
    return sum((usage.get(key) or 0) * price for key, price in PRICE.items()) / 1e6


def attempt(study, prompt, arm, model, effort, cap, thinking=False, context=None, extra=None, scene=None):
    out = study / 'runs' / f"{prompt['id']}--{arm}--{model}.json"
    if out.exists():
        return json.loads(out.read_text())
    context = context or harness.input_context([], [], prompt['prompt'], prompt['prompt'], compact=True)
    # SCENE is the displayed figure of a review-room turn. Such a turn gets what the room sends, which offers edits of the program.
    instructions = harness.for_turn(context) if scene else contract(study, 'studio' if extra else arm)
    name = CLAUDE_MODEL if model == 'claude' else DEFAULT_MODEL
    record = dict(prompt=prompt['id'], domain=prompt['domain'], passage=prompt['prompt'], arm=arm, model=name,
                  effort=effort if model == 'claude' else 'default', harnessRevision=harness.revision(),
                  instructionsSha256=hashlib.sha256(instructions.encode()).hexdigest(),
                  instructionChars=len(instructions), started=datetime.now(timezone.utc).isoformat(),
                  usage={}, commands=[], rejected=[], **(extra or {}))
    if model == 'claude':
        with SPEND:
            if spent[0] >= cap:
                return dict(record, state='skipped', error='Spend cap reached before this draw.')
        if thinking:  # Diagnostic: keep Claude's summarized thinking beside the draw.
            record['thinkingSummary'] = []
        chunks = stream_anthropic(context, record['usage'].update, instructions=instructions, model=name,
                                  effort=effort, time_limit=300,
                                  on_thinking=record['thinkingSummary'].append if thinking else None)
    else:
        chunks = stream_http('direct', context, record['usage'].update, model=name,
                             instructions_override=instructions, time_limit=300)
    raw = []
    started = time.perf_counter()
    try:
        for delta in chunks:
            if not raw:
                record['firstTextMs'] = round((time.perf_counter() - started) * 1000)
            raw.append(delta)
        record['state'] = 'finished'
    except Exception as error:
        record.update(state='failed', error=str(error) or type(error).__name__)
    record.update(totalMs=round((time.perf_counter() - started) * 1000), rawOutput=''.join(raw))
    if thinking and 'thinkingSummary' in record:
        record['thinkingSummary'] = ''.join(record['thinkingSummary'])
    if model == 'claude':
        record['costUsd'] = round(cost(record['usage']), 4)
        with SPEND:
            spent[0] += record['costUsd']
    note = {}
    with RENDER:  # Matplotlib text measurement is not thread-safe.
        try:
            for event in app.events(strip_fences(iter([record['rawOutput']]), note), scene=scene or [], recover_commands=True):
                if event['type'] == 'command':
                    record['commands'].append(event['command'])
                elif event['type'] == 'rejected':
                    record['rejected'].append({k: event[k] for k in ('command', 'message')})
        except Exception as error:
            record.setdefault('error', str(error) or type(error).__name__)
            record['state'] = 'failed'
    reply = re.search(r'"op"\s*:\s*"(\w+)"', record['rawOutput'])
    record.update(note, replyOp=reply and reply.group(1), replyChars=len(record['rawOutput']), codeChars=sum(len(c.get('program') or json.dumps(c)) for c in record['commands'])
                  or len(record['rawOutput']),
                  helpers=sorted(set(HELPER.findall(record['rawOutput']))))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, ensure_ascii=False, indent=1))
    print(prompt['id'], arm, model, record['state'], len(record['commands']), 'ok', len(record['rejected']), 'rejected',
          record.get('totalMs'), record.get('costUsd'), flush=True)
    return record


def replay(study):
    """Render each rejected live output again with the current renderer, as a separate record."""
    for path in sorted((study / 'runs').glob('*.json')):
        source = json.loads(path.read_text())
        if source.get('replayOf') or not source.get('rejected'):
            continue
        record = {k: v for k, v in source.items() if k not in ('commands', 'rejected', 'error', 'state')}
        record.update(replayOf=path.name, harnessRevision=harness.revision(), commands=[], rejected=[],
                      started=datetime.now(timezone.utc).isoformat())
        try:
            for event in app.events(strip_fences(iter([source['rawOutput']]), {}), scene=[], recover_commands=True):
                if event['type'] == 'command':
                    record['commands'].append(event['command'])
                elif event['type'] == 'rejected':
                    record['rejected'].append({k: event[k] for k in ('command', 'message')})
            record['state'] = 'finished'
        except Exception as error:
            record.update(state='failed', error=str(error) or type(error).__name__)
        path.with_name(path.stem + '--replay.json').write_text(json.dumps(record, ensure_ascii=False, indent=1))
        print(path.stem, 'replay:', len(record['commands']), 'ok',
              [r['message'][:160] for r in record['rejected']], flush=True)


def render(raw):
    """Draw a saved model reply with today's renderer: (commands, rejection messages)."""
    commands, rejected = [], []
    with RENDER:
        try:
            for event in app.events(iter([raw]), scene=[], recover_commands=True):
                if event['type'] == 'command':
                    commands.append(event['command'])
                elif event['type'] == 'rejected':
                    rejected.append(event['message'])
        except Exception as error:
            rejected.append(str(error) or type(error).__name__)
    return commands, rejected


def retry(study, repeats, workers, letters='abcdef', soft=False, name='retry', room=False, request=None):
    """Draw each case in STUDY/cases.json again, with the machine check's defects as the only added message.

    A case names a saved first draw. Its defects come from today's renderer, or, for a case marked
    recordedRejection, from the rejection the draw received when it was made. With SOFT the message
    also lists the defects that leave a readable figure, and one of those is enough for a retry.
    With ROOM the redraw gets the instructions of a review-room turn, with the first figure displayed, so it
    can answer with an edit of the program. REQUEST replaces the sentence that asks for the correction.
    """
    import layout_audit
    jobs = []
    for case in json.loads((study / 'cases.json').read_text()):
        source = json.loads((study.parent / case['study'] / 'runs' / (case['run'] + '.json')).read_text())
        commands, rejected = render(source['rawOutput'])
        if case.get('recordedRejection'):
            defects = layout_audit.hard_defects(rejection=source['rejected'][0]['message'])
            scene, recent = [], defects + ['The rejected command: ' + json.dumps(source['rejected'][0]['command'], ensure_ascii=False)]
            shown = dict(commands=[], rejected=source['rejected'])
        else:
            defects = layout_audit.hard_defects(commands[0]) if commands else layout_audit.hard_defects(rejection=(rejected or ['No command.'])[0])
            scene, recent = commands, defects
            shown = dict(commands=commands, rejected=[dict(command={}, message=m) for m in rejected] if not commands else [])
        softer = layout_audit.soft_defects(commands[0]) if soft and commands and not case.get('recordedRejection') else []
        recent = recent + softer
        first = study / 'runs' / f"{case['id']}--first--sol.json"
        first.parent.mkdir(parents=True, exist_ok=True)
        first.write_text(json.dumps(dict(source, prompt=case['id'], arm='first', copiedFrom=case['study'] + '/' + case['run'],
                                         defects=defects, softDefects=softer, checkedWith=harness.revision(), **shown), ensure_ascii=False, indent=1))
        if not defects and not softer:
            print(case['id'], 'has no defect with this renderer; not retried', flush=True)
            continue
        context = harness.input_context(recent, scene, request or layout_audit.RETRY_REQUEST, source['passage'], compact=True)
        prompt = dict(id=case['id'], domain=source.get('domain'), prompt=source['passage'])
        for letter in letters[:repeats]:
            jobs.append((prompt, name + '-' + letter, context, dict(retryOf=first.name, defects=defects, softDefects=softer,
                                                                    **(dict(request=request) if request else {})), scene if room else None))
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(lambda job: attempt(study, job[0], job[1], 'sol', 'default', 0, context=job[2], extra=job[3], scene=job[4]), jobs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', type=Path)
    parser.add_argument('--prompts', nargs='+')
    parser.add_argument('--replay', action='store_true', help='Re-render rejected outputs offline; no model calls.')
    parser.add_argument('--arms', nargs='+', default=['current', 'core', 'primitives'])
    parser.add_argument('--models', nargs='+', default=['claude', 'sol'])
    parser.add_argument('--effort', default='medium')
    parser.add_argument('--cap', type=float, default=3.0, help='Stop new Claude draws after this many dollars.')
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--soft', action='store_true', help='With --retry: also report the defects that leave a readable figure.')
    parser.add_argument('--letters', default='abcdef', help='Names for the retry arms, one letter each.')
    parser.add_argument('--name', default='retry', help='With --retry: the first part of the arm names.')
    parser.add_argument('--room', action='store_true', help='With --retry: send what a review-room turn sends, which offers edits of the displayed program.')
    parser.add_argument('--request', type=Path, help='With --retry: a file with the sentence that asks for the correction.')
    parser.add_argument('--retry', type=int, metavar='N', help='Redraw the cases in STUDY/cases.json N times each with the machine check\'s defects. Sol only.')
    parser.add_argument('--thinking', action='store_true',
                        help="Diagnostic: also save Claude's summarized thinking. Keep such runs out of timing claims.")
    args = parser.parse_args()
    if args.replay:
        return replay(args.study)
    if args.retry:
        return retry(args.study, args.retry, args.workers, args.letters, args.soft, args.name, args.room,
                     args.request.read_text().strip() if args.request else None)
    # A study can carry its own prompts, such as storyboard versions of bank topics.
    local = args.study / 'prompts.json'
    bank = {p['id']: p for p in json.loads((local if local.exists() else ROOT / 'evaluation/engineering/prompts.json').read_text())}
    for done in (args.study / 'runs').glob('*--claude*.json') if (args.study / 'runs').is_dir() else ():
        saved = json.loads(done.read_text())
        spent[0] += 0 if saved.get('replayOf') else saved.get('costUsd') or 0
    jobs = [(bank[p], arm, model) for model in args.models for p in args.prompts for arm in args.arms]
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(lambda job: attempt(args.study, *job, args.effort, args.cap, args.thinking), jobs))
    print('Claude spend so far: $%.2f' % spent[0])


if __name__ == '__main__':
    main()
