"""Execute one frozen matched bank stage with complete source and provenance."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ENG=ROOT/'evaluation/engineering'
sys.path[:0]=[str(ROOT),str(ENG)]
from evaluation.learning.coverage import assigned_stage
from evaluation.learning.sheet import commands
from export_trial import export
from harness import for_turn,input_context
from pilot import MODELS,deadline
from providers import stream_http
from trial import measure

FOLDER=ENG/'native-sheet'
def read(p):return json.loads(p.read_text())
def save(p,d):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n');tmp.replace(p)

def run(row,arm):
    file=FOLDER/f"{row['id']}--luna--{arm}.json"
    context=input_context([],[],row['prompt'])
    contract=for_turn(context) if arm=='parent' else (HERE/'sheet.txt').read_text()
    sig=hashlib.sha256(contract.encode()).hexdigest()
    if file.exists():
        prior = read(file)
        if prior['prompt'] != row['prompt'] or sig != prior['instructionsSha256']:
            raise ValueError('Sealed drawer inputs changed. Start a new study.')
        if prior['status'] == 'running':
            raise ValueError('An attempt is still running or interrupted. Inspect its record before proceeding.')
        return
    folder=FOLDER/'contracts';folder.mkdir(exist_ok=True)
    (folder/(sig+'.txt')).write_text(contract)
    report=dict(id=row['id'],condition=arm,model=MODELS['luna'],prompt=row['prompt'],context=json.loads(context),
                instructionsSha256=sig,commands=[],status='running',timeoutSeconds=75)
    with file.open('x') as f:json.dump(report,f)
    raw=[];start=time.monotonic()
    try:
        with deadline(75),closing(stream_http('direct',context,lambda u:report.update(usage=u),model=report['model'],instructions_override=contract)) as stream:
            def record():
                for part in stream:
                    if not raw:report['firstDeltaMs']=round(1000*(time.monotonic()-start))
                    raw.append(part);yield part
            measure(record() if arm=='parent' else commands(record()),report)
        report['status']='complete'
    except Exception as exc:report.update(status='failed',error=str(exc) or type(exc).__name__)
    report.update(rawOutput=''.join(raw),elapsedMs=round((time.monotonic()-start)*1000))
    if arm=='sheet':
        # The normal parser sees a complete compiled panel; the provider clock starts at its first delta.
        if 'firstDeltaMs' in report:report['firstTextMs']=report['firstDeltaMs']
        if report.get('totalMs'):report['charsPerSecond']=len(report['rawOutput'])*1000/max(1,report['totalMs']-report['firstTextMs'])
    save(file,report)
    if any(c.get('op')=='panel' for c in report['commands']):
        try:export(report,file.with_suffix('.png'))
        except Exception as e:report['exportError']=str(e);save(file,report)
    print(file.stem,report['status'],report.get('firstRenderedPanelMs'),report.get('error',''),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=('development','validation','test'));stage=parser.parse_args().stage
    bank={r['id']:r for r in read(ENG/'prompts.json')};plan=read(FOLDER/'plan.json')
    for name in ('development', 'validation', 'test'):
        if any(assigned_stage(bank[key]) != name for key in plan[name]):
            raise SystemExit('The planned prompts disagree with the frozen bank assignments.')
    if len(set(plan['development'] + plan['validation'] + plan['test'])) != sum(len(plan[s]) for s in ('development','validation','test')):
        raise SystemExit('Repeated prompt in study plan.')
    if stage!='development':
        prior='development' if stage=='validation' else 'validation'
        if not read(FOLDER/(prior+'-assessment.json'))['advance']:raise SystemExit('Prior stage did not advance.')
    for i,ident in enumerate(plan[stage]):
        for arm in (plan['arms'] if i==0 else reversed(plan['arms'])):run(bank[ident],arm)
