"""Run one bounded development round. The proposer sees development evidence alone."""
import argparse
import json
from pathlib import Path
import re
from batch import HERE, better, comparison, counts, execute, read
from review import digest, stream_http, MODELS

def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n');tmp.replace(path)

def improve(number,live):
    folder=HERE/'rounds'/f'{number:03d}'
    folder.mkdir(parents=True,exist_ok=True)
    config=read(HERE.parent/'blind/calibration.json')
    parent=HERE/'navigation.txt'
    baseline=HERE/'runs/development'
    history=[dict(problem=read(HERE/'manifest.json')['problem'],attempt='Compare a traced reading path in both orders',
                  prediction=read(HERE/'manifest.json')['prediction'],observed=comparison(config,baseline))]
    for prior in range(1,number):
        directory=folder.parent/f'{prior:03d}'
        previous=read(directory/'selection.json')
        history.append(previous)
        if previous['selected']:
            parent=directory/'rubric.txt';baseline=directory/'judgments'
    source=parent.read_text()
    prior_votes=comparison(config,baseline)
    examples=[]
    for family,winner in config['preferred'].items():
        ids=[c['id'] for c in config['figures'] if c['family']==family]
        executions=[read(baseline/('--'.join(order)+'.json')) for order in (ids,ids[::-1])]
        examples.append(dict(family=family,observed=prior_votes[family],humanPreference=winner,
                             attempts=[dict(order=r['order'],response=r.get('review'),error=r.get('error')) for r in executions]))
    instructions="""You engineer a blind visual reviewer. Use the development memory to propose one small transferable change to the current reviewer rubric. Explain the failure and prior attempted fixes, predict which development cases will change, and flag a regression risk. The replacement rubric itself must apply to unrelated future topics: exclude case identities, benchmark topics, answers, ground truth, authors and revision order. Preserve the required JSON fields traceA, traceB, reason, choice (A/B/tie) for the reviewer. Give actionable visual inspection instructions. Return only JSON with nonempty string fields diagnosis, change, predicted, risk, rubric."""
    prompt=json.dumps(dict(current=source,history=history,development=examples),ensure_ascii=False)
    file=folder/'proposal.json'
    if not file.exists():
        if not live:raise ValueError('Use --live for a new round')
        proposal=dict(model=MODELS['sol'],instructions=instructions,input=json.loads(prompt),
                      parentSha256=digest(source.encode()),status='running')
        with file.open('x') as f:json.dump(proposal,f)
        chunks=[]
        try:
            for chunk in stream_http('direct',prompt,lambda u:proposal.update(usage=u),model=proposal['model'],
                                     instructions_override=instructions,output_limit=2200):
                chunks.append(chunk)
            answer=json.loads(''.join(chunks))
            for k in ('diagnosis','change','predicted','risk','rubric'):
                if not isinstance(answer[k],str) or not answer[k].strip():raise ValueError('Incomplete proposal')
            if not all(k in answer['rubric'] for k in ('traceA','traceB','reason','choice')) or len(answer['rubric'])>6000:
                raise ValueError('Proposal changes the judge interface or exceeds the rubric budget')
            if re.search(r'\b(FFT|Fourier|cache|jitter|sinusoid|inverse sampling|F0[1-8])\b',answer['rubric'],re.I):
                raise ValueError('Rubric contains a development subject or specimen ID')
            proposal.update(status='complete',proposal=answer)
        except Exception as exc:proposal.update(status='failed',error=str(exc))
        finally:proposal['raw']=''.join(chunks);save(file,proposal)
    proposal=read(file)
    if proposal['parentSha256']!=digest(source.encode()):raise ValueError('Development parent changed')
    record=dict(round=number,model=MODELS['sol'],sample='four development families',
                parentSha256=proposal['parentSha256'],selected=False,incumbent=counts(prior_votes))
    if proposal['status']=='complete':
        a=proposal['proposal'];rubric=a['rubric'];(folder/'rubric.txt').write_text(rubric)
        execute(config,rubric,folder/'judgments',live)
        votes=comparison(config,folder/'judgments')
        record.update(diagnosis=a['diagnosis'],edit=a['change'],predicted=a['predicted'],risk=a['risk'],
                      observed=votes,fixed=[k for k,v in votes.items() if v['result']=='match' and prior_votes[k]['result']!='match'],
                      missed=[k for k,v in votes.items() if v['result']!='match'],candidate=counts(votes),
                      selected=better(counts(votes),counts(prior_votes)))
    else:record['error']=proposal.get('error','Incomplete proposer call')
    save(folder/'selection.json',record)
    return record

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('round',type=int)
    p.add_argument('--live',action='store_true',help='At most one proposal and eight image comparisons')
    args=p.parse_args()
    if args.round<1:p.error('Use a positive round number')
    print(json.dumps(improve(args.round,args.live),indent=2))
