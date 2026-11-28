"""Local library replay of the exact numeric fixture behind the reader-selected drawing."""
import argparse
import json
from pathlib import Path
import sys
import time
import quickjs
import hashlib
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from export_trial import export
from window_product import calculate

def replay():
    source=ROOT/'evaluation/engineering/native-sheet/matched-filter--luna--sheet.json'
    original=json.loads(source.read_bytes())
    selected=json.loads((ROOT/'evaluation/grader/pulse-alignment/human-outcome.json').read_bytes())
    digest=hashlib.sha256(source.with_suffix('.png').read_bytes()).hexdigest()
    if selected['hashes'][1]!=digest or selected['readerChoice']!='after':
        raise ValueError('Seed differs from the final reader selection.')
    ctx=quickjs.Context()
    ctx.set_time_limit(1)
    ctx.set_memory_limit(8_000_000)
    data=json.loads(ctx.eval(original['commands'][0]['program'].split('function poly(')[0]+'\nJSON.stringify({signal,h,scores,peak})'))
    _,_,computed,_=calculate(data['signal'],data['h'],'energy')
    if not np.allclose(computed,data['scores'],rtol=1e-12,atol=1e-14) or int(np.argmax(computed))!=data['peak']:
        raise ValueError('Original and replay disagree on the score curve.')
    command=dict(op='panel',id='main',kind='window-product',title='Matched Filtering Finds the Pulse at Sample 54',
                 headline='Matched Filtering Finds the Pulse at Sample 54',signal=data['signal'],weights=data['h'],
                 normalization='energy',key='Each bar is one sample times its corresponding weight, divided by the total squared weight. The best start has the largest sum.')
    out=HERE/'matched-filter--library--same-data.json'
    rec=dict(mode='offline',source=source.name,sourceBatch=source.parent.name,
             replayKind='New library rendering of the original numeric example',originalObjective=original['prompt'],
             parentSha256=digest,commands=[command],scoreCount=len(computed),maxScoreError=float(max(abs(computed-data['scores']))))
    start=time.monotonic()
    try:export(rec,out.with_suffix('.png'))
    except Exception as exc:rec.update(error=str(exc));raise
    finally:
        rec['totalMs']=round(1000*(time.monotonic()-start))
        out.write_text(json.dumps(rec,indent=2)+'\n')

def register():
    from review_studio import database, register as add_source, revision, pin_objective
    plan, = json.loads((ROOT/'evaluation/grader/pulse-alignment/manifest.json').read_bytes())
    path = HERE/'matched-filter--library--same-data.json'
    rec = json.loads(path.read_bytes())
    with database() as db:
        add_source(db,plan['room'],plan['title'],ROOT/plan['before'])
        pin_objective(db,plan['room'],rec['originalObjective'])
        add_source(db,plan['room'],plan['title'],ROOT/plan['after'],plan['description'],
                   parent='initial',ident=plan['revision'])
        revision(db,plan['room'],'window-evidence',plan['revision'],
                 'How does a matched filter locate a pulse in noise? Same original samples and weights, with two alignments shown.',
                 'Auto Fig · local library replay',rec['commands'],path.with_suffix('.png').read_bytes())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register',action='store_true',help='Load the saved comparison chain into the review studio.')
    if parser.parse_args().register:
        register()
    else:
        replay()
