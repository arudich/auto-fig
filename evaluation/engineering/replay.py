"""Replay a saved stream failure offline with the installed parser and renderer."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from export_trial import export
from trial import measure


def replay(path, output):
    source = json.loads(path.read_text())
    report = dict(source=path.name, sourceBatch=path.parent.name, mode='offline', commands=[])
    try:
        chunks = [source['rawOutput']] if 'rawOutput' in source else map(json.dumps,source['commands'])
        measure(chunks, report, payload_kind=source.get('payloadKind'))
    except ValueError as exc:
        report['error'] = str(exc)
    output.mkdir(parents=True, exist_ok=True)
    if any(c['op']=='panel' for c in report['commands']):
        export(report, output / (path.stem+'.png'))
    (output / path.name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports',nargs='+',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    for path in args.reports:
        if args.out.resolve()==path.resolve().parent:
            parser.error('Write offline results to a separate directory.')
        replay(path,args.out)
