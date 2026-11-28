"""Render two declared views of the exact saved inputs, preserving offline provenance."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from export_trial import export
from trial import measure


def main(source):
    original = json.loads(source.read_text())
    for view in ('trends','snapshots'):
        folder = source.parent.parent / ('diffusion-'+view)
        folder.mkdir(exist_ok=True)
        path = folder / source.name
        report = dict(mode='offline',source=source.name,sourceBatch=source.parent.name,
                      commands=[],view=view)
        with path.open('x') as claim:
            json.dump(dict(report,status='running'),claim)
        try:
            panel, = original['commands']
            if panel['kind'] != 'diffusion':
                raise ValueError('Choose a single computed diffusion panel.')
            measure([json.dumps(dict(panel,view=view))],report)
            export(report,path.with_suffix('.png'))
        except Exception as exc:
            report['error'] = str(exc)
            raise
        finally:
            path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    main(parser.parse_args().source)
