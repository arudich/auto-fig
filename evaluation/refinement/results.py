"""Build report data from immutable figures, image reviews and actual request timings."""
import json
from PIL import Image
from refinement_studies import catalog,ROOT,RUNS

def results():
    topics={'lbfgs','red-black-tree'}
    settings={('luna','luna','baseline'),('luna','terra','baseline'),('terra','luna','baseline'),('luna','luna','verified')}
    chains=[c for c in catalog() if c['topic'] in topics and (c['drawer'],c['critic'],c.get('protocol','baseline')) in settings]
    if len(chains)!=len(topics)*len(settings):raise ValueError('The matched experiment is incomplete.')
    rows=[]
    for c in chains:
        stages=c['stages']
        judge=c.get('agentAssessment',{})
        outcome=judge.get('winner') or ('same pixels' if len(stages)>1 and stages[0]['sha']==stages[-1]['sha']
                                        else 'no revision' if len(stages)==1 else 'unjudged')
        stage_times=[json.loads((ROOT/s['run']).read_text()).get('firstRenderedPanelMs') for s in stages]
        rows.append(dict(topic=c['title'],drawer=c['drawer'],critic=c['critic'],protocol=c.get('protocol','baseline'),
                         revisions=len(stages)-1,outcome=outcome,stop=c['stop'],firstPanelMs=stage_times))
    selected=next(c for c in chains if c['room']=='chain-lbfgs--luna--luna--verified')
    examples=[]
    for s,label in zip(selected['stages'],('Draft','Edit 1','Edit 2')):
        with Image.open(ROOT/s['image']) as im:
            examples.append(dict(key=label,path=s['image'],width=im.width,height=im.height))
    votes=[]
    folder=RUNS/'lbfgs--luna--luna--verified'
    for f in sorted(folder.glob('comparison-step-*.json')):
        d=json.loads(f.read_text());r=d.get('review',{});choice=r.get('choice')
        votes.append(dict(order=d['order'],winner=d['order']['AB'.index(choice)] if choice in ('A','B') else choice,reason=r.get('reason')))
    attempts=[json.loads(p.read_text()) for c in chains for p in (RUNS/c['room'].removeprefix('chain-')).glob('*.json')
              if p.name not in ('chain.json','layout-replay.json')]
    seeds=[json.loads((ROOT/p).read_text()) for p in {c['stages'][0]['run'] for c in chains}]
    return dict(chains=rows,examples=examples,stepVotes=votes,totalCalls=len(attempts)+len(seeds),
                partialSeeds=sum(bool(r.get('error')) for r in seeds),failedCalls=sum(r.get('status')=='failed' for r in attempts),
                offlineRepair='The app displayed raw equation markup. An offline replay of edit 1 fixes the spacing and symbols. Grader votes refer to the original pixels.',
                readerQuestion='Would you keep the first L-BFGS edit or the second? Which critic suggestion helped or hurt?',
                next='Use the reader’s preferred stopping point to test an early-stop rule on new prompts.')
