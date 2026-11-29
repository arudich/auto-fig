"""Render an unchanged recorded data-reporting response with the current library."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from export_trial import export
from trial import measure

from . import load_case


def replay(source, destination):
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    initial = json.loads(source.read_bytes())
    topic = initial['topic']
    _, dataset, digest = load_case(topic)
    if digest != initial['datasetSha256']:
        raise ValueError('The prepared dataset changed since the original draw.')
    raw = initial['rawOutput']
    record = dict(topic=topic, model=initial['model'], mode='local',
                  condition='exact model response replay', source=str(source),
                  datasetSha256=digest, rawSha256=sha256(raw.encode()).hexdigest(),
                  commands=[], layout={})
    try:
        measure(iter([raw]), record, dataset=dataset)
        export(record, destination.with_suffix('.png'), layout=record['layout'], stroke_audit=True)
        record['status'] = 'complete'
    except (ValueError, RuntimeError) as error:
        record.update(status='failed', error=str(error))
    destination.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    for source in args.sources:
        result = replay(source, args.out/source.name)
        for panel in result['layout'].get('panels', []):
            counts = {key: len(panel.get(key, []))
                      for key in ('covered', 'clipped', 'overlaps', 'strokeLabelRisks')}
            print(source.stem, counts)
        print(source.stem, result['status'], result.get('error', ''), flush=True)
