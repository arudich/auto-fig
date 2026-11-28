"""Assemble the handoff from saved human events, attempts, and rendered evidence."""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'evaluation/feedback/standalone-check'
ENG=ROOT/'evaluation/engineering'
def read(path):return json.loads(path.read_bytes())

def data():
    outcome=read(ROOT/'evaluation/grader/pulse-alignment/human-outcome.json')
    labels={}
    for arm in ('ordinary','trace'):
        labels[arm]={'reviseRecovered':0,'acceptedRecognized':0,'failed':0}
        for case in read(HERE/'plan.json')['cases']:
            rec=read(ROOT/'evaluation/refinement/runs'/(case['id']+'--single-read-'+arm)/'critic-attempt-1.json')
            if rec['imageSha256']!=case['sha256']:raise ValueError('Review pixels changed')
            if rec['status']!='complete':labels[arm]['failed']+=1
            elif rec['review']['verdict']==case['label']:
                labels[arm]['reviseRecovered' if case['label']=='revise' else 'acceptedRecognized']+=1
    path=ENG/'window-product/matched-filter--library--same-data.json'
    replay=read(path)
    if replay['parentSha256']!=outcome['hashes'][1]:raise ValueError('Replay parent changed')
    png=path.with_suffix('.png')
    with Image.open(png) as im:
        example=dict(key='Revised Figure',path=str(png.relative_to(ROOT)),width=im.width,height=im.height,sha256=hashlib.sha256(png.read_bytes()).hexdigest())
    return dict(readerChoice=outcome['readerChoice'],criticOutcome=outcome['result'],
                readerGrades={arm:{k:v['value'] for k,v in row.items()} for arm,row in outcome['judgments'].items()},
                independentVerdicts=labels,replayedScores=replay['scoreCount'],maxScoreError=replay['maxScoreError'],
                examples=[example],newImage='Local library replay using identical samples and weights',
                separateProbe='Current Luna drew a queue time series. Shortlisting elicited correct weights and both averages, but the live envelope failed. A general parser fix rendered the identical response offline.')

if __name__=='__main__':print(json.dumps(data(),indent=2))
