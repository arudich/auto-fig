"""Run one isolated direct-subscription drawing trial, or replay its commands offline."""
import argparse
import json
import sys
import time
from pathlib import Path

from app import events
from harness import input_context, revision
from providers import DEFAULT_MODEL, stream_http


def measure(chunks, report, *, vector_data=None, payload_kind=None, scene=(), dataset=None):
    started = time.perf_counter()
    for event in events(chunks, report_progress=True, scene=scene, vector_data=vector_data,
                        payload_kind=payload_kind, dataset=dataset):
        elapsed = round((time.perf_counter() - started) * 1000)
        if event['type'] == 'modelText':
            report['firstTextMs'] = elapsed
        elif event['type'] == 'command':
            command = event['command']
            report['commands'].append(command)
            if 'svg' in event:
                report.setdefault('firstRenderedPanelMs', elapsed)
                report.setdefault('panels', []).append({
                    'id': command['id'], 'kind': command['kind'], 'readyMs': elapsed,
                    'renderMs': round(event['renderMs'], 2)})
        else:
            report['totalMs'] = elapsed
            report['charsPerSecond'] = event['charsPerSecond']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--live', metavar='PASSAGE')
    mode.add_argument('--replay', type=Path, metavar='REPORT')
    args = parser.parse_args()
    report = {'revision':revision(), 'commands':[]}
    if args.replay:
        prior = json.loads(args.replay.read_text())
        report.update(mode='offline', sourceRevision=prior['revision'])
        chunks = (json.dumps(c) for c in prior['commands'])
    else:
        report.update(mode='direct', model=DEFAULT_MODEL, passage=args.live, reasoningEffort='provider default')
        prompt = input_context([],[],args.live)
        def capture():
            for delta in stream_http('direct', prompt, lambda usage: report.update(usage=usage), model=DEFAULT_MODEL):
                raw.append(delta)
                yield delta
        raw = []
        chunks = capture()
    try:
        measure(chunks, report)
    except Exception as error:
        report['error'] = str(error)
        if args.live:
            # Finish this same response so the failed command and usage are reviewable.
            try:
                for _ in chunks:
                    pass
            except Exception as tail_error:
                report['streamError'] = str(tail_error)
            report['rawOutput'] = ''.join(raw)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int('error' in report)


if __name__ == '__main__':
    sys.exit(main())
