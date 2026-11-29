"""Read a saved drawing matrix and produce run-level and per-arm metrics."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


def outcome(path):
    run = json.loads(path.read_bytes())
    if run.get('mode') == 'offline':
        return None
    image = path.with_suffix('.png')
    layout = run.get('layout', {}).get('panels', [])
    panels = [p for p in run['commands'] if p.get('op') == 'panel']
    usage = run.get('usage', {})
    state = ('complete' if run['status'] == 'complete' and image.is_file() else
             'partial' if image.is_file() else
             'running' if run['status'] == 'running' else 'missing')
    return dict(topic=run['id'], arm=run['condition'], state=state, image=str(image) if image.is_file() else None,
                firstMs=run.get('firstRenderedPanelMs'), requestMs=run.get('elapsedMs'), inputTokens=usage.get('input_tokens'),
                outputTokens=usage.get('output_tokens'), kinds=[p['kind'] for p in panels],
                usesHelper=any('fig.stateRows(' in p.get('program','') for p in panels),
                clipped=sum(len(p['clipped']) for p in layout), overlaps=sum(p['overlapCount'] for p in layout),
                auditedPanels=len(layout), record=str(path), recordSha256=sha256(path.read_bytes()).hexdigest(),
                imageSha256=sha256(image.read_bytes()).hexdigest() if image.is_file() else None,
                outcomeDetail=run.get('error') or run.get('exportError'))


def summarize(folder):
    paths = sorted(folder.glob('*--*--*.json'))
    runs = [r for path in paths if (r := outcome(path)) is not None]
    arms = []
    for arm in sorted({r['arm'] for r in runs}):
        group = [r for r in runs if r['arm'] == arm]
        first = [r['firstMs'] for r in group if r['firstMs'] is not None]
        arms.append(dict(arm=arm, attempts=len(group), counts=dict(Counter(r['state'] for r in group)),
                         structured=sum('state-rows' in r['kinds'] for r in group),
                         medianFirstMs=median(first) if first else None, rendered=len(first),
                         clipped=sum(r['clipped'] for r in group), overlaps=sum(r['overlaps'] for r in group),
                         auditedPanels=sum(r['auditedPanels'] for r in group)))
    batch = folder / 'batch.json'
    return dict(runs=runs, arms=arms, inferenceSeconds=round(sum(r['requestMs'] or 0 for r in runs)/1000,3),
                runner=json.loads(batch.read_bytes()) if batch.exists() else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.folder), indent=2, ensure_ascii=False))
