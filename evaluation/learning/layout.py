"""Measure potential text collisions on saved commands, checking PNG parity on each replay."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from export_trial import export


def replay(source, out):
    record = json.loads(source.read_text())
    original = source.with_suffix('.png')
    if not original.is_file():
        raise ValueError('A paired original PNG is required.')
    path = out/source.name
    run = dict(mode='offline', source=source.name, sourceBatch=source.parent.name, commands=record['commands'],
               replayKind='Inspect vector text bounds', layout={})
    out.mkdir(exist_ok=True, parents=True)
    with path.open('x') as file:
        json.dump(dict(run,status='running'),file)
    start = time.monotonic()
    try:
        png = path.with_suffix('.png')
        export(record, png, layout=run['layout'])
        run['sourcePngSha256'] = hashlib.sha256(original.read_bytes()).hexdigest()
        run['replayedPngSha256'] = hashlib.sha256(png.read_bytes()).hexdigest()
        if run['sourcePngSha256'] != run['replayedPngSha256']:
            raise ValueError('Replayed pixels or PNG encoding differ from the original.')
        run['status'] = 'complete'
    except Exception as exc:
        run.update(status='failed', error=str(exc))
    run['totalMs'] = round((time.monotonic()-start)*1000)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(run,indent=2,ensure_ascii=False)+'\n')
    temp.replace(path)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('records', nargs='+', type=Path)
    p.add_argument('--out',required=True,type=Path)
    args=p.parse_args()
    for source in args.records:
        replay(source,args.out)
