"""Bounded, resumable reviewer selection. Human labels are joined only after pixel-only calls."""
import argparse
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'blind'))
from pairs import run
from review import digest

def read(path):
    return json.loads(path.read_text())

def comparison(config, results):
    verdicts={}
    for family,preferred in config['preferred'].items():
        ids=[c['id'] for c in config['figures'] if c['family']==family]
        votes=[]
        for order in (ids,ids[::-1]):
            path=results/('--'.join(order)+'.json')
            if path.exists():
                record=read(path)
                if record['order']!=order:raise ValueError('Mismatched order')
                if record['status']=='complete':
                    choice=record['review']['choice']
                    votes.append('tie' if choice=='tie' else order['AB'.index(choice)])
        result='incomplete'
        if len(votes)==2:
            result=('abstain' if votes[0]!=votes[1] or 'tie' in votes else 'match' if votes[0]==preferred else 'reverse')
        verdicts[family]=dict(result=result,votes=votes)
    return verdicts

def counts(rows):
    return {k:sum(v['result']==k for v in rows.values()) for k in ('match','reverse','abstain','incomplete')}

def better(candidate,baseline):
    net=lambda r:r['match']-r['reverse']
    return not(candidate['incomplete'] or baseline['incomplete']) and net(candidate)>net(baseline) and candidate['reverse']<=baseline['reverse']

def execute(config, rubric, dest, live):
    dest.mkdir(parents=True,exist_ok=True)
    for order_flip in (False,True):
        for index,family in enumerate(config['preferred']):
            pair=[c for c in config['figures'] if c['family']==family]
            if (index%2==1)!=order_flip:pair.reverse()
            out=dest/('--'.join(c['id'] for c in pair)+'.json')
            if out.exists():
                d=read(out)
                if d['rubricSha256']!=digest(rubric.encode()) or d['imageSha256']!=[c['sha256'] for c in pair]:
                    raise ValueError('Frozen inputs changed for '+str(out))
            elif live:
                d=run(pair,rubric,out)
                if d['status']=='failed' and not d['raw']:return
    return

def batch(live):
    plan=read(HERE/'manifest.json')
    dev,transfer=(read(HERE/plan[k]) for k in ('development','transfer'))
    candidate,incumbent=((HERE/plan[k]).read_text() for k in ('candidate','incumbent'))
    base=HERE.parent/'blind/pairs'
    execute(dev,incumbent,base,False)
    trials=HERE/'runs'
    execute(dev,candidate,trials/'development',live)
    reference=comparison(dev,base)
    observed=comparison(dev,trials/'development')
    selected=better(counts(observed),counts(reference))
    outcome=dict(manifestSha256=digest((HERE/'manifest.json').read_bytes()),candidateSha256=digest(candidate.encode()),
                 development=dict(incumbent=reference,candidate=observed),selected=selected,shadowEligible=False)
    if selected:
        records={}
        for name,rubric in [('incumbent',incumbent),('candidate',candidate)]:
            dest=trials/('transfer-'+name)
            execute(transfer,rubric,dest,live)
            records[name]=comparison(transfer,dest)
        a,b=(counts(records[k]) for k in ('candidate','incumbent'))
        outcome.update(transfer=records,shadowEligible=better(a,b) and a['match']>=3 and a['reverse']==0)
    outcome['decision']=('shadow rank only' if outcome['shadowEligible'] else 'keep current grader; use reviews for diagnosis')
    (HERE/'outcome.json').write_text(json.dumps(outcome,indent=2)+'\n')
    return outcome

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Execute missing requests within the fixed round budget')
    print(json.dumps(batch(parser.parse_args().live),indent=2))
