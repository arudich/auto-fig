"""Blind paired preference with reversed presentation order and fresh calls."""
import json
import time
from pathlib import Path

from review import HERE, ROOT, MODELS, digest, pixels_only, stream_http


def run(cases, rubric, out, *, readiness=False,model='sol'):
    images = [(ROOT/c['path']).read_bytes() for c in cases]
    if [digest(i) for i in images] != [c['sha256'] for c in cases]:
        raise ValueError('Specimens changed')
    record = dict(model=MODELS[model],order=[c['id'] for c in cases],rubricSha256=digest(rubric.encode()),
                  imageSha256=[digest(i) for i in images],status='running')
    with out.open('x') as f:
        json.dump(record,f)
    start=time.monotonic()
    chunks=[]
    try:
        a,b=map(pixels_only,images)
        for delta in stream_http('direct','Figure A',lambda u:record.update(usage=u),model=record['model'],
                                 preview_png=a,comparison_png=b,instructions_override=rubric,output_limit=1600):
            chunks.append(delta)
        answer=json.loads(''.join(chunks))
        if answer['choice'] not in ('A','B','tie') or not all(isinstance(answer.get(k),str) and answer[k].strip() for k in ('traceA','traceB','reason')):
            raise ValueError('Invalid comparative verdict')
        if readiness and (any(answer.get(k) not in ('ready','revise') for k in ('readinessA','readinessB'))
                          or any(not isinstance(answer.get(k),str) or not answer[k].strip() for k in ('sharedObstacle','repair'))):
            raise ValueError('Missing standalone judgment')
        record.update(status='complete',review=answer)
    except Exception as exc:
        record.update(status='failed',error=str(exc))
    finally:
        record.update(elapsedMs=round(1000*(time.monotonic()-start)),raw=''.join(chunks))
        temp=out.with_suffix('.tmp')
        temp.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
        temp.replace(out)
    print(out.stem, record['status'],flush=True)
    return record


if __name__=='__main__':
    config=json.loads((HERE/'calibration.json').read_text())
    rubric=(HERE/'pair-rubric.txt').read_text()
    folder=HERE/'pairs'
    folder.mkdir(exist_ok=True)
    for reverse in (False,True):
        for index,family in enumerate(config['preferred']):
            cases=[c for c in config['figures'] if c['family']==family]
            if (index%2==1) != reverse:
                cases.reverse()
            path=folder/('--'.join(c['id'] for c in cases)+'.json')
            if path.exists():
                continue
            result=run(cases,rubric,path)
            if result['status']=='failed' and not result['raw']:
                break
        else:
            continue
        break
