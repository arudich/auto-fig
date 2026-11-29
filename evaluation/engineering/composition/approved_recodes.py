"""Rebuild three reader-reviewed figures from short drawing programs without inference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXTURES = HERE / 'approved-recodes'
sys.path.insert(0, str(ROOT))

from export_trial import export


CASES = {
    'binary-search': {
        'headline': 'Binary Search Halves the Remaining Range',
        'height': 506,
        'original': 'examples/binary-search/binary-search.png',
        'source': 'examples/binary-search/draw.py',
        'evidence': ['Four binary probes', 'Three kept ranges', 'Ten linear checks before the hit',
                     'Both check counts and worst-case runtimes'],
    },
    'four-card-parity': {
        'headline': 'Four Face-Up Cards: The Parity Code',
        'height': 1403,
        'original': 'examples/four-card-parity/four-card-parity.png',
        'source': 'examples/four-card-parity/draw.py',
        'evidence': ['Repeated suit and choice of the first card', 'Twelve hearts narrowed to six',
                     'Candidate numbers aligned with permutations', 'Separate player and accomplice stages'],
    },
    'hysteresis': {
        'headline': 'How Hysteresis Keeps a Cooling Fan From Chattering',
        'title': 'One Temperature Sequence, Two Switching Rules',
        'height': 509,
        'original': 'evaluation/engineering/semantic-frames/fresh-transfer/hysteresis-switching--sol--full.png',
        'source': 'evaluation/engineering/semantic-frames/fresh-transfer/hysteresis-switching--sol--full.json',
        'evidence': ['Temperature, time and both state rows share sample columns',
                     'Both purple columns compare the same 49 °C reading',
                     'The 52 °C and 48 °C thresholds and 50 °C cutoff remain visible',
                     'Six switches compared with two switches'],
    },
}


def source_size(path):
    if path.suffix == '.json':
        return len(json.loads(path.read_text())['commands'][0]['program'].strip().encode())
    return len(path.read_text().strip().encode())


def generate(folder):
    folder.mkdir(exist_ok=True, parents=True)
    summary = []
    for name, case in CASES.items():
        program = (FIXTURES / f'{name}.js').read_text().strip()
        panel = dict(op='panel', id='main', kind='vector', headline=case['headline'],
                     title=case.get('title', ''), height=case['height'], program=program, fitLabels=True)
        if panel['title']:
            panel['titleRole'] = 'subtitle'
        output = folder / f'{name}--local--recode'
        layout = {}
        record = dict(id=name, model='local', condition='approved-reference recode',
                      mode='local', commands=[panel], layout=layout)
        try:
            export(record, output.with_suffix('.png'), layout=layout, stroke_audit=True)
            record['status'] = 'complete'
        except (ValueError, RuntimeError) as error:
            record.update(status='failed', error=str(error))
            output.with_suffix('.png').unlink(missing_ok=True)
        output.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
        original = ROOT / case['original']
        counts = dict(
            clippedLabels=sum(len(p['clipped']) for p in layout.get('panels', [])),
            overlappingLabels=sum(p['overlapCount'] for p in layout.get('panels', [])),
            croppedStrokes=sum(p['croppedGeometryCount'] for p in layout.get('panels', [])),
        ) if layout else {}
        row = dict(id=name, original=case['original'], originalSha256=sha256(original.read_bytes()).hexdigest(),
                   originalSource=case['source'], originalSourceBytes=source_size(ROOT / case['source']),
                   recodeSourceBytes=len(program.encode()), status=record['status'],
                   visualChecks=case['evidence'], **counts)
        summary.append(row)
        print(name, record['status'], row['originalSourceBytes'], row['recodeSourceBytes'], counts, flush=True)
    (folder / 'comparison.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    return all(row['status'] == 'complete' and not any(
        row[key] for key in ('clippedLabels', 'overlappingLabels', 'croppedStrokes')) for row in summary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, nargs='?', default=FIXTURES)
    raise SystemExit(0 if generate(parser.parse_args().folder) else 1)
