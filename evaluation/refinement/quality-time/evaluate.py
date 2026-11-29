"""Separate rendered quality from the measured serial cost of each workflow."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from secrets import SystemRandom
from statistics import median

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACKET = ROOT/'.local/quality-time-grading'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def path_for(case,drawer,critic):
    return HERE.parent/'runs'/f"{case['id']}--{HERE.name}-{drawer}-{critic}"/'workflow.json'


def prepare():
    PACKET.mkdir(parents=True,exist_ok=True)
    file = PACKET/'key.json'
    key = read(file) if file.exists() else {}
    plan = read(HERE/'plan.json')
    for case in plan['cases']:
        workflow_paths = [path_for(case,*arm) for arm in plan['paths']]
        if not all(p.is_file() for p in workflow_paths):
            continue
        exposures = list(case['seed'].values())
        for p in workflow_paths:
            exposures.extend(read(p)['edits'])
        indexed = {}
        for path in dict.fromkeys(exposures):
            png = (ROOT/path).with_suffix('.png')
            if png.exists():
                indexed.setdefault(digest(png),[]).append(path)
        if not any(k.startswith(case['id']+'-') for k in key):
            choices = list(indexed)
            SystemRandom().shuffle(choices)
            for i, sha in enumerate(choices,1):
                key[f"{case['id']}-{i}"] = dict(sha256=sha, runs=indexed[sha])
        for label,item in key.items():
            if not label.startswith(case['id']+'-'):
                continue
            png = (ROOT/item['runs'][0]).with_suffix('.png')
            assert digest(png) == item['sha256']
            with Image.open(png) as image:
                r = image.convert('RGB')
                r.thumbnail((660,880))
                r.save(PACKET/f'{label}.jpg', quality=88)
            print(label)
    file.write_text(json.dumps(key,indent=2)+'\n')


def measurements():
    plan=read(HERE/'plan.json')
    archived=HERE/'grading-key.json'
    key=read(archived if archived.is_file() else PACKET/'key.json')
    grades=read(HERE/'masked-grades.json')
    assert set(key)==set(grades)
    scores={}
    for label,spec in key.items():
        score, finding=grades[label]
        assert len(score)==3 and all(type(s)==int and 0<=s<=2 for s in score)
        for path in spec['runs']:
            assert digest((ROOT/path).with_suffix('.png'))==spec['sha256']
            scores[path]=dict(score=score,finding=finding,sha=spec['sha256'])

    def draw(path,seed=False):
        d=read(ROOT/path)
        t=d.get('elapsedMs') if seed else d.get('requestMs')
        s=scores.get(path)
        bad=any(p['clipped'] or p['overlapCount'] for p in d.get('layout',{}).get('panels',[]))
        usable=bool(s and s['score'][:2]==[2,2] and s['score'][2]>=1 and not bad)
        complete=d['status']=='complete' and not d.get('exportError')
        visual_polish=usable and s['score'][2]==2
        high=visual_polish and complete
        return dict(path=path,artifact=str(Path(path).with_suffix('.png')) if s else None,
                    status='complete' if complete else 'partial' if s else 'missing',
                    elapsedMs=t, firstMs=d.get('firstRenderedPanelMs'),usable=usable,
                    visualPolish=visual_polish,polished=high,
                    score=s['score'] if s else None,finding=s['finding'] if s else d.get('error'),labelGuard=bad)

    workflows=[]
    for case in plan['cases']:
        for drawer in case['seed']:
            seed=draw(case['seed'][drawer],seed=True)
            workflows.append(dict(topic=case['id'],drawer=drawer,critic='none',seed=seed,
                    final=seed,result='one draw',reviewMs=0,redrawMs=0,spentMs=seed['elapsedMs'],
                    hitMs=seed['elapsedMs'] if seed['polished'] else None))
        for drawer,critic in plan['paths']:
            p=path_for(case,drawer,critic)
            assert p.is_file(), p
            m=read(p)
            seed=draw(m['seed'],seed=True)
            review_ms=0
            if m['reviews']:
                c=read(ROOT/m['reviews'][0])
                assert c['imageSha256']==digest((ROOT/m['seed']).with_suffix('.png'))==m['seedSha256']
                assert json.loads(c['prompt'])['originalQuestion']==m['question']
                review_ms=c['elapsedMs']
            edit=draw(m['edits'][0]) if m['edits'] else None
            if edit:
                raw=read(ROOT/edit['path'])
                assert raw['parentSha256']==m['seedSha256'] and raw['originalObjective']==m['question']
                if m['reviews']:
                    assert raw['criticism']==m['reviews'][0]
            final=edit if edit and edit['artifact'] else seed
            redraw_ms=(edit['elapsedMs'] or 0) if edit else 0
            spent=seed['elapsedMs']+review_ms+redraw_ms
            hit=seed['elapsedMs'] if seed['polished'] else spent if final['polished'] else None
            workflows.append(dict(topic=case['id'],drawer=drawer,critic=critic,seed=seed,final=final,edit=edit,
                                  result=m['status'],reviewMs=review_ms,redrawMs=redraw_ms,spentMs=spent,hitMs=hit,
                                  review=m['reviews'][0] if m['reviews'] else None))
    totals=[]
    names={('luna','none'):'Luna Once',('sol','none'):'Sol Once',('luna','luna'):'Luna + Luna Critic',
           ('luna','sol'):'Luna + Sol Critic',('sol','luna'):'Sol + Luna Critic',('luna','self'):'Luna Self-Revision',
           ('terra','none'):'Terra Once',('terra','terra'):'Terra + Terra Critic'}
    for arm,name in names.items():
        rows=[r for r in workflows if (r['drawer'],r['critic'])==arm]
        if not rows:
            continue
        hits=[r['hitMs'] for r in rows if r['hitMs'] is not None]
        def med(values):
            return round(median(values)/1000,1) if values else None
        totals.append(dict(path=name,cases=len(rows),usable=sum(r['final']['usable'] for r in rows),
                           polished=sum(r['final']['polished'] for r in rows),
                           visualPolish=sum(r['final']['visualPolish'] for r in rows),
                           newUsable=sum(r['final']['usable'] and not r['seed']['usable'] for r in rows),
                           lostUsable=sum(r['seed']['usable'] and not r['final']['usable'] for r in rows),
                           newPolish=sum(r['final']['polished'] and not r['seed']['polished'] for r in rows),
                           lostPolish=sum(r['seed']['polished'] and not r['final']['polished'] for r in rows),
                           medianSpentSeconds=med([r['spentMs'] for r in rows]),
                           medianFirstPanelSeconds=med([r['seed']['firstMs'] for r in rows if r['seed']['firstMs'] is not None]),
                           medianTimeToPolishedSeconds=med(hits), hits=len(hits),
                           medianReviewerSeconds=med([r['reviewMs'] for r in rows if r['reviewMs']]),
                           medianRedrawSeconds=med([r['redrawMs'] for r in rows if r['redrawMs']]),
                           outcomes=dict(Counter(r['result'] for r in rows))))
    return dict(totals=totals,workflows=workflows,artifacts=key)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['prepare','measure'])
    p.add_argument('--study',type=Path,default=HERE)
    args=p.parse_args()
    HERE=args.study.resolve()
    PACKET=ROOT/'.local'/(HERE.name+'-grading')
    if args.command=='prepare':
        prepare()
    else:
        print(json.dumps(measurements(),ensure_ascii=False,indent=2))
