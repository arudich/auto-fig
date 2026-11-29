"""Replay exact compact draw outputs without contacting a provider."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parent)]

from export_trial import export
from trial import measure


def replay(stage, destination, condition):
    output = HERE / destination
    output.mkdir(exist_ok=True)
    for source in sorted((HERE / stage).glob(f'*--sol--{condition}.json')):
        original = json.loads(source.read_text())
        raw = original.get('rawOutput','')
        if not raw:
            continue
        report = dict(id=original['id'], model=original['model'], condition=condition,
                      mode='offline', sourceBatch=f'semantic-frames/{stage}', source=source.name,
                      instructionsSha256=original.get('instructionsSha256') or sha256(original['instructions'].encode()).hexdigest(),
                      rawSha256=sha256(raw.encode()).hexdigest(),
                      originalStatus=original['status'], commands=[], layout={})
        try:
            measure(iter([raw]),report,scene=original.get('context',{}).get('scene',[]))
            export(report,output / source.with_suffix('.png').name,layout=report['layout'])
            report['status']='complete'
        except (ValueError, RuntimeError) as exc:
            report.update(status='failed',error=str(exc))
        with (output / source.name).open('x') as file:
            json.dump(report,file,ensure_ascii=False,indent=2)
            file.write('\n')
        print(source.name,report['status'],report.get('error',''))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage')
    parser.add_argument('destination')
    parser.add_argument('--condition',default='compact')
    args=parser.parse_args()
    replay(args.stage,args.destination,args.condition)
