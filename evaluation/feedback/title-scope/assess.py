"""Join sealed headline verdicts with the expectations and archived revision evidence."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def read(path):
    return json.loads(path.read_bytes())

def assessment():
    room=read(ROOT/'evaluation/human/reader-rooms/pulse-alignment.json')
    revisions={r['id']:r for r in room['revisions']}
    child=revisions['lesson-headline']
    parent=revisions[child['parent']]
    cases=[]
    for case in read(HERE/'plan.json')['cases']:
        result=dict(case=case['id'],expected=case['expected'],source=case['source'])
        for arm in ('generic','lesson'):
            path=ROOT/'evaluation/refinement/runs'/(case['id']+'--title-scope-'+arm)/'critic-attempt-1.json'
            trial=read(path)
            assert json.loads(trial['prompt'])==dict(readerQuestion=case['question'],displayedHeadline=case['title'])
            result[arm]=trial['review']['verdict']
        cases.append(result)
    body=lambda rev:[{k:v for k,v in p.items() if k not in ('title','headline')} for p in rev['scene']]
    assert body(parent)==body(child)
    return dict(cases=cases,correct={arm:sum(r[arm]==r['expected'] for r in cases) for arm in ('generic','lesson')},
                before=parent['scene'][0]['headline'],after=child['scene'][0]['headline'],preservedPanels=len(child['scene']),
                correctedImage='evaluation/human/reader-rooms/images/'+child['sha']+'.png',
                interpretation='Six selected editorial cases. A headline verdict does not grade the rest of the slide.')
if __name__=='__main__':
    (HERE/'assessment.json').write_text(json.dumps(assessment(),indent=2,ensure_ascii=False)+'\n')
