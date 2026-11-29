"""Read exact composition comparison PNGs without supplying their prompts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT/'evaluation/blind'),str(ROOT),str(HERE.parent)]
from pairs import run
from pilot import deadline

RUBRIC = HERE/'story-reader.txt'
TOPICS = ('cyclic-remainder-witness','friction-cone-grip','screw-pitch-force-distance',
          'z-plane-sample-stability','sequential-vs-snapshot-update')


def read(path):
    return json.loads(path.read_bytes())


def freeze(folder, study=None):
    folder.mkdir(exist_ok=False)
    topics = TOPICS
    images = HERE / 'production-replayed'
    if study:
        images = HERE / (study + '-replayed')
        topics = [case['id'] for case in read(HERE / study / 'frozen.json')['plan']['cases']]
    pairs=[]
    for index, topic in enumerate(topics):
        arms=('app','native') if index%2 else ('native','app')
        cases=[]
        for arm in arms:
            path=images/f'{topic}--sol--{arm}.png'
            cases.append(dict(id=arm,path=str(path.relative_to(ROOT)),sha256=sha256(path.read_bytes()).hexdigest()))
        pairs.append(dict(id=topic,cases=cases))
    (folder/'rubric.txt').write_bytes(RUBRIC.read_bytes())
    (folder/'frozen.json').write_text(json.dumps(dict(
        purpose='Independent reading of visible mechanism, order and role continuity. Exact replays.',
        sourceStudy=study or 'production-comparison', budget=dict(solCalls=len(pairs),retries=0),
        rubricSha256=sha256(RUBRIC.read_bytes()).hexdigest(),cases=pairs),indent=2)+'\n')


def live(folder):
    plan=read(folder/'frozen.json')
    with ThreadPoolExecutor(max_workers=3) as workers:
        return max(workers.map(lambda row:subprocess.call([
            sys.executable,__file__,str(folder),'pair',row['id']]),plan['cases']))


def pair(folder, key):
    plan=read(folder/'frozen.json')
    rubric=(folder/'rubric.txt').read_text()
    if sha256(rubric.encode()).hexdigest()!=plan['rubricSha256']:
        raise ValueError('The frozen reader rubric changed.')
    case=next(row for row in plan['cases'] if row['id']==key)
    with deadline(110):
        run(case['cases'],rubric,folder/f'{key}--pair.json',readiness=True,model='sol')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('action',choices=('freeze','live','pair'))
    parser.add_argument('key',nargs='?')
    parser.add_argument('--study', choices=('replication',), help='Review all eight exact replay pairs from the replication.')
    args=parser.parse_args()
    if args.action=='freeze':
        freeze(args.folder, args.study)
    elif args.action=='pair':
        pair(args.folder,args.key)
    else:
        raise SystemExit(live(args.folder))
