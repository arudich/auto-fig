"""Compare saved drawer outputs and prepare linked review rooms in a bounded batch."""
import argparse
from datetime import datetime, timezone
import json
import sys
from pathlib import Path
from batch import HERE, read
from pairs import run
from review import ROOT,digest
from prospective import comparison_objective
import review_studio

def wave(manifest, live, *, readiness=False, model='sol'):
    plan=read(manifest)
    output=manifest.parent/'wave-results'
    output.mkdir(exist_ok=True)
    outcome=read(HERE/'outcome.json')
    rubric=(HERE/'navigation.txt' if outcome['shadowEligible'] else HERE.parent/'blind/pair-rubric.txt').read_text()
    if readiness:
        rubric=(HERE/'standalone.txt').read_text()
    queue_file=manifest.parent/'queue.json'
    prior={r['room']:r for r in read(queue_file)} if queue_file.exists() else {}
    entries=[]
    for item in plan:
        room=review_studio.token(item['room'])
        before,after=(ROOT/item[key] for key in ('before','after'))
        objective=comparison_objective(before,after)
        brief=rubric
        if item.get('readerQuestion'):
            brief+='\nReader task: '+objective+'\nComparison question: '+item['readerQuestion']
        cases=[]
        for key in ('before','after'):
            path=(ROOT/item[key]).with_suffix('.png')
            cases.append(dict(id=key,path=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes())))
        votes=[]
        for pair in (cases,cases[::-1]):
            dest=output/(room+'--'+pair[0]['id']+'-first.json')
            if not dest.exists() and live:run(pair,brief,dest,readiness=readiness,model=model)
            if not dest.exists():continue
            record=read(dest)
            if record['model'].split('-')[-1] != model:
                raise ValueError('Use a new study folder for a different judge.')
            if record['rubricSha256']!=digest(brief.encode()) or record['imageSha256']!=[c['sha256'] for c in pair]:
                raise ValueError('Saved inputs differ. Start a new wave directory.')
            if record['status']=='complete':
                choice=record['review']['choice']
                votes.append('tie' if choice=='tie' else pair['AB'.index(choice)]['id'])
        consistent=len(votes)==2 and votes[0]==votes[1] and votes[0]!='tie'
        pick=votes[0] if consistent else None
        if live:
            with review_studio.database() as db:
                review_studio.register(db,room,item['title'],ROOT/item['before'])
                review_studio.pin_objective(db,room,objective)
                review_studio.register(db,room,item['title'],ROOT/item['after'],item['description'],
                                       parent='initial',ident=item['revision'])
        sealed=prior.get(room,{})
        if sealed.get('sealedAt') and (sealed['images']!=cases or sealed['votes']!=votes or sealed['rubricSha256']!=digest(brief.encode())):
            raise ValueError('Sealed wave changed. Start a new wave directory.')
        sealed_at=sealed.get('sealedAt') or (datetime.now(timezone.utc).isoformat() if len(votes)==2 else None)
        entries.append(dict(room=room,images=cases,votes=votes,shadowPreference=pick,humanDecision=None,
                            rubricSha256=digest(brief.encode()),sealedAt=sealed_at,
                            route='retain for sampling' if consistent else 'prioritize for calibration',
                            url='review.html?room='+room+'&v='+item['revision']+'&compare=1'))
    (manifest.parent/'queue.json').write_text(json.dumps(entries,indent=2)+'\n')
    return entries

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    p.add_argument('--live',action='store_true',help='Up to two fresh judge calls per listed pair; register local rooms')
    p.add_argument('--readiness',action='store_true',help='Also audit shared obstacles and standalone readiness in a new wave directory.')
    p.add_argument('--model',choices=('luna','terra','sol'),default='sol')
    args=p.parse_args()
    print(json.dumps(wave(args.manifest,args.live,readiness=args.readiness,model=args.model),indent=2))
