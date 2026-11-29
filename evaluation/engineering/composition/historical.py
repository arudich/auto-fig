"""Replay archived Sol panels under two library revisions without inference."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def select(atlas, all_kinds=False, all_models=False, all_panels=False):
    seen = {}
    for row in json.loads(atlas.read_bytes()):
        if (not all_models and row['model'] != 'sol') or row['group'] in ('offline replays','Sol report generation'):
            continue
        file = ROOT / row['path']
        record = json.loads(file.read_bytes())
        if (not isinstance(record,dict) or record.get('mode') in ('local','offline') or
                (not all_models and record.get('model') != 'gpt-6.2-sol')):
            continue
        panels = [panel for panel in record.get('commands', []) if panel.get('op') == 'panel'
                  and (all_kinds or panel.get('kind') in ('vector', 'frames'))]
        for panel in panels if all_panels else panels[:1]:
            key = sha256(json.dumps(panel,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
            if key not in seen:
                seen[key] = dict(panel=panel,sources=[])
            if row['path'] not in seen[key]['sources']:
                seen[key]['sources'].append(row['path'])
    return seen


def configure(location):
    sys.path.insert(0, str(location))


def replay(job):
    from figures import render

    key, entry = job
    start=perf_counter()
    try:
        art=render(entry['panel'])
        ET.fromstring(art)
        outcome=dict(status='complete',sha256=sha256(art.encode()).hexdigest())
    except (ValueError, RuntimeError, ET.ParseError) as error:
        outcome=dict(status='failed',error=str(error))
    outcome['renderMs']=round((perf_counter()-start)*1000,3)
    return key,outcome


def batch(location, cases, workers):
    with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn'),
                             initializer=configure, initargs=(location,)) as pool:
        return dict(pool.map(replay,cases.items(),chunksize=6))


def run(atlas, previous, workers, all_kinds=False, all_models=False, all_panels=False):
    cases = select(atlas, all_kinds, all_models, all_panels)
    files=subprocess.check_output(['git','ls-tree','--name-only',previous],cwd=ROOT,text=True).splitlines()
    files=[file for file in files if Path(file).suffix in ('.py','.md','.js','.json')]
    with TemporaryDirectory(prefix='autofig-layout-baseline-') as path:
        archive=subprocess.check_output(['git','archive',previous,'--',*files],cwd=ROOT)
        subprocess.run(['tar','-xf','-','-C',path],input=archive,check=True)
        before=batch(path,cases,workers)
    after=batch(ROOT,cases,workers)
    entries=[]
    for key, case in cases.items():
        a,b=before[key],after[key]
        transition=(f"{a['status']} → {b['status']}" if a['status']!=b['status'] else
                    'identical SVG' if a['status']=='complete' and a['sha256']==b['sha256'] else
                    'changed SVG' if a['status']=='complete' else 'still rejected')
        entries.append(dict(commandSha256=key,kind=case['panel']['kind'],sources=case['sources'],
                            before=a,after=b,transition=transition))
    return dict(atlasSha256=sha256(atlas.read_bytes()).hexdigest(),baseline=previous,
                candidate=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                uniquePanels=len(entries),kinds=Counter(row['kind'] for row in entries),
                allModels=all_models, allPanels=all_panels,
                transitions=Counter(row['transition'] for row in entries),
                medianRenderMs={state:round(median(row[state]['renderMs'] for row in entries
                                                   if row[state]['status']=='complete'),3)
                                for state in ('before','after')},
                entries=entries)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    parser.add_argument('--atlas',type=Path,default=ROOT/'evaluation/report/observations.json')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--all-kinds', action='store_true', help='Include every archived first panel format.')
    parser.add_argument('--all-models', action='store_true', help='Include saved panels from every earlier model.')
    parser.add_argument('--all-panels', action='store_true', help='Check every saved panel in each response.')
    args=parser.parse_args()
    print(json.dumps(run(args.atlas, args.baseline, args.workers, args.all_kinds, args.all_models, args.all_panels),
                     ensure_ascii=False, indent=2))
