"""Account for exact renderer replays even when the figure has no editorial grade."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINEERING = HERE.parent
ROOT = HERE.parents[2]


def render_status(record):
    if record.get('status') != 'complete' or record.get('error') or record.get('exportError'):
        return 'failed'
    return 'rendered'


def read(path):
    return json.loads(path.read_bytes())


def audit():
    batches = {}
    for path in sorted(HERE.glob('*/*--sol--*.json')):
        replay = read(path)
        if replay.get('mode') != 'offline':
            continue
        source = ENGINEERING / replay['sourceBatch'] / replay['source']
        live = read(source)
        if sha256(live['rawOutput'].encode()).hexdigest() != replay['rawSha256']:
            raise ValueError('Response bytes changed: ' + str(source.relative_to(ROOT)))
        original_png = source.with_suffix('.png')
        replayed_png = path.with_suffix('.png')
        before, after = render_status(live), render_status(replay)
        panels = replay.get('layout', {}).get('panels', [])
        label_defects = sum(len(p['clipped'])+p['overlapCount'] for p in panels)
        same_png = (original_png.read_bytes() == replayed_png.read_bytes()
                    if original_png.is_file() and replayed_png.is_file() else None)
        batches.setdefault(path.parent.name, []).append(dict(
            source=str(source.relative_to(ROOT)), replay=str(path.relative_to(ROOT)),
            rawSha256=replay['rawSha256'], rendererSha256=replay.get('rendererSha256'),
            before=before, after=after, identicalPng=same_png,
            labelDefects=label_defects if panels else None,
            liveError=live.get('error') or live.get('exportError'),
            replayError=replay.get('error') or replay.get('exportError'),
        ))
    return {
        name: dict(n=len(rows), outcomes=Counter(r['before']+' → '+r['after'] for r in rows),
                   identicalPng=sum(r['identicalPng'] is True for r in rows),
                   changedPng=sum(r['identicalPng'] is False for r in rows),
                   visibleLabelDefects=sum(bool(r['labelDefects']) for r in rows), rows=rows)
        for name, rows in batches.items()
    }


if __name__ == '__main__':
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
