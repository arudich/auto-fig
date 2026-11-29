"""Audit capability exposure and replay saved first vector panels without model calls."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
import re
import sys
from time import perf_counter
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from figures import render
from harness import MATCHED_VIEW_GUIDE

HELPERS = ('compare','probe')
ATLAS = ROOT/'evaluation/report/observations.json'


def read(path):
    return json.loads(path.read_bytes())


def audit(atlas,kind='vector'):
    contracts = {}
    for path in (ROOT/'evaluation').rglob('*.txt'):
        raw = path.read_bytes()
        contracts[sha256(raw).hexdigest()] = raw.decode('utf-8',errors='replace')
    trials = []
    panels = {}
    for row in read(atlas):
        if row['group'] in ('Sol report generation','offline replays'):
            continue
        record = read(ROOT/row['path'])
        if not isinstance(record,dict) or not record.get('model') or record.get('mode')=='offline':
            continue
        panel = next((c for c in record.get('commands',[]) if c.get('op')=='panel'),None)
        if not panel or panel.get('kind')!=kind:
            continue
        name = sha256(json.dumps(panel,sort_keys=True).encode()).hexdigest()
        panels[name] = panel
        contract = record.get('instructions') or contracts.get(record.get('instructionsSha256',record.get('contractSha256')))
        known = isinstance(contract,str)
        offered = [helper for helper in HELPERS if known and 'fig.'+helper+'(' in contract]
        used = [helper for helper in HELPERS if re.search(r'\bfig\.'+helper+r'\s*\(',panel.get('program',''))]
        trials.append(dict(record=row['path'],topic=row['topic'],model=record['model'],panel=name,
                           recordedStatus=row['status'],knownReference=known,offered=offered,sourceCalls=used,
                           nativeOffered=known and 'top-level views:' in contract,
                           matchedHint=known and MATCHED_VIEW_GUIDE in contract,
                           nativeUsed=isinstance(panel.get('views'),list) and bool(panel['views'])))
    return trials,panels


def replay(item):
    name,panel = item
    try:
        svg = render(panel)
        root = ElementTree.fromstring(svg)
        return name,dict(status='rendered', svgSha256=sha256(svg.encode()).hexdigest(),
                         viewports=len(root.findall('{*}svg')))
    except (ValueError,ElementTree.ParseError) as error:
        return name,dict(status='rejected',error=str(error))


def run(atlas, workers, kind='vector'):
    started = perf_counter()
    trials,panels = audit(atlas,kind)
    with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn')) as pool:
        results = dict(pool.map(replay,panels.items(),chunksize=4))
    exposed = [r for r in trials if r['offered']]
    common=dict(atlasSha256=sha256(atlas.read_bytes()).hexdigest(),workers=workers,
                wallSeconds=round(perf_counter()-started,2),uniquePanels=len(results),
                rendererOutcomes=dict(Counter(r['status'] for r in results.values())),panelReplays=results)
    if kind!='vector':
        return dict(common,kind=kind,firstPanelRecords=len(trials),firstPanelTrials=trials)
    return dict(common,firstVectorRecords=len(trials),
                knownReferences=sum(r['knownReference'] for r in trials), sawHelpers=len(exposed),
                directCallsWhenOffered=sum(bool(set(r['offered']) & set(r['sourceCalls'])) for r in exposed),
                sawNativeViews=sum(r['nativeOffered'] for r in trials),
                sawMatchedHint=sum(r['matchedHint'] for r in trials),
                usedNativeViews=sum(r['nativeUsed'] for r in trials),
                scope='Saved first vector commands from model runs. References may be missing for older records. Source calls count direct calls in the program text. Local replays exercise SVG generation.',
                firstVectorTrials=trials)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--atlas',type=Path,default=ATLAS)
    parser.add_argument('--workers',type=int,choices=range(1,9),default=4)
    parser.add_argument('--kind',choices=('vector','frames'),default='vector')
    args = parser.parse_args()
    print(json.dumps(run(args.atlas,args.workers,args.kind),ensure_ascii=False,indent=2))
