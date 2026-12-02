"""Draw one figure with Claude through Review Studio's compact first-draw request and save the attempt.

Usage: .venv/bin/python evaluation/handoff/claude-takeover/draw.py PROMPT.md OUT_STEM [--effort medium]
Writes OUT_STEM.json (input hash, instructions hash, raw output, commands, rejections, usage, timings).
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import app  # noqa: E402
import harness  # noqa: E402
from model_compare import strip_fences  # noqa: E402
from providers import CLAUDE_MODEL, stream_anthropic  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prompt', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--effort', default='medium')
    parser.add_argument('--model', default=CLAUDE_MODEL)
    parser.add_argument('--revise', type=Path, help='Earlier attempt JSON; PROMPT is then the revision request.')
    args = parser.parse_args()
    text = args.prompt.read_text().strip()
    scene, objective = [], text
    if args.revise:
        previous = json.loads(args.revise.read_text())
        scene, objective = previous['commands'], previous.get('objective') or previous['passage']
    context = harness.input_context([], scene, text, objective, compact=True)
    instructions = harness.for_turn(context)
    record = dict(model=args.model, effort=args.effort, harnessRevision=harness.revision(), passage=text,
                  objective=objective, revises=str(args.revise) if args.revise else None,
                  inputSha256=hashlib.sha256(context.encode()).hexdigest(),
                  instructionsSha256=hashlib.sha256(instructions.encode()).hexdigest(),
                  started=datetime.now(timezone.utc).isoformat(), usage={}, commands=[], rejected=[])
    raw, note = [], {}
    started = time.perf_counter()
    chunks = stream_anthropic(context, record['usage'].update, instructions=instructions, model=args.model,
                              effort=args.effort, time_limit=300)

    def captured():
        for delta in chunks:
            raw.append(delta)
            yield delta
    try:
        for event in app.events(strip_fences(captured(), note), scene=scene, recover_commands=True):
            if event['type'] == 'command':
                record['commands'].append(event['command'])
                record.setdefault('firstPanelMs', round((time.perf_counter() - started) * 1000))
            elif event['type'] == 'rejected':
                record['rejected'].append({k: event[k] for k in ('command', 'message')})
        record['state'] = 'finished'
    except Exception as error:
        record.update(state='failed', error=str(error))
    if args.revise:
        final = {p['id']: p for p in scene}
        for command in record['commands']:
            final[command['id']] = command
        record['newCommands'], record['commands'] = record['commands'], list(final.values())
    record.update(totalMs=round((time.perf_counter() - started) * 1000), rawOutput=''.join(raw), **note)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=1))
    print(record['state'], len(record['commands']), 'commands', len(record['rejected']), 'rejected',
          record.get('error', ''), [r['message'][:200] for r in record['rejected']], record['usage'], record['totalMs'])


if __name__ == '__main__':
    main()
