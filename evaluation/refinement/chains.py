"""Run bounded, independently resumable drawer/critic chains from the engineering bank."""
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
sys.path[:0]=[str(ROOT),str(ENG),str(ROOT/'evaluation/blind')]
from evaluation.learning.coverage import assigned_stage, manifest
from pilot import MODELS, deadline, run as draw_seed
from pairs import run as paired_review
from review import pixels_only
from export_trial import export
from harness import for_turn,input_context
from providers import stream_http
from review_language import with_ste
from trial import measure

BANK={row['id']:row for row in json.loads((ENG/'prompts.json').read_text())}
ARMS=(('luna','luna'),('luna','terra'),('terra','luna'))
ORIGINAL_STUDY_TOPICS=('lbfgs','red-black-tree')
DEFAULT_TOPICS=tuple(topic for topic in ORIGINAL_STUDY_TOPICS if topic not in manifest()['challengeOnly'])
ROUNDS=2

def read(path):
    return json.loads(path.read_text())

def save(path,record):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
    temp.replace(path)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def scene_after(prior,commands):
    scene={p['id']:p for p in prior}
    for c in commands:
        if c['op']=='panel':scene[c['id']]=c
        elif c['op']=='delete':scene.pop(c['id'],None)
    return list(scene.values())

def attempt(folder,stage,base,perform,retry):
    """Never silently repeat billed calls. Preserve interrupted and failed attempts."""
    paths=sorted(folder.glob(stage+'-attempt-*.json'))
    if paths:
        last=read(paths[-1])
        if last['status']=='complete' or not retry or len(paths)>=2:return paths[-1],last
    path=folder/(stage+'-attempt-'+str(len(paths)+1)+'.json')
    record=dict(base,status='running')
    with path.open('x') as f:json.dump(record,f)
    start=time.monotonic()
    try:
        with deadline(125):perform(record,path)
        record['status']='complete'
    except Exception as exc:
        record.update(status='failed',error=str(exc) or type(exc).__name__)
    finally:
        record['elapsedMs']=round(1000*(time.monotonic()-start))
        save(path,record)
    print(folder.name,path.stem,record['status'],record.get('error',''),flush=True)
    return path,record

def chain(topic,drawer,critic,retry=False,protocol='baseline'):
    row=BANK[topic]
    variant='' if protocol=='baseline' else '--'+protocol
    folder=HERE/'runs'/(f'{topic}--{drawer}--{critic}'+variant)
    folder.mkdir(parents=True,exist_ok=True)
    seed=ENG/'chain-seeds'/f'{topic}--{drawer}--current.json'
    if not seed.exists():
        seed.parent.mkdir(exist_ok=True)
        draw_seed(row,drawer,'current',seed.parent,100)
    initial=read(seed)
    if initial.get('exportError') or not seed.with_suffix('.png').exists():
        raise ValueError(f'Missing rendered seed: {seed}')
    objective=row['prompt']
    if initial['prompt']!=objective:raise ValueError('Seed question differs from the bank')
    scene=scene_after([],initial['commands'])
    image=seed.with_suffix('.png')
    stages=[dict(id='initial',run=str(seed.relative_to(ROOT)),image=str(image.relative_to(ROOT)),sha=digest(image))]
    if initial.get('error'):stages[0]['streamWarning']=initial['error']
    history=[]
    stop='Round limit reached'
    for ix in range(1,ROUNDS+1):
        critic_rubric=(HERE/'critic.txt').read_text()
        if protocol=='design':
            from visual_review import instructions as design_instructions
            critic_rubric=design_instructions()
        if protocol=='verified':critic_rubric+='\n'+(HERE/'verified-critic.txt').read_text()
        critic_rubric=with_ste(critic_rubric)
        def critique(rec,path):
            with closing(stream_http('direct',objective,lambda u:rec.update(usage=u),model=MODELS[critic],
                         preview_png=pixels_only(image.read_bytes()),instructions_override=critic_rubric,output_limit=1200)) as stream:
                rec['raw']=''.join(stream)
            answer=json.loads(rec['raw'])
            if answer.get('decision') not in ('finish','revise') or not all(isinstance(answer.get(k),str)
                  and answer[k].strip() for k in ('trace','observation','instruction','preserve')):
                raise ValueError('Incomplete critique')
            rec['review']=answer
        p,c=attempt(folder,'critic-'+str(ix),dict(phase='critic',model=MODELS[critic],prompt=objective,
                    instructions=critic_rubric,image=stages[-1]['image'],imageSha256=digest(image)),critique,retry)
        if c['imageSha256']!=digest(image) or c['prompt']!=objective:raise ValueError('Critique inputs changed')
        stages[-1]['criticism']=str(p.relative_to(ROOT))
        if c['status']!='complete':
            stop='Critic '+c['status'];break
        feedback=c['review']
        if feedback['decision']=='finish':
            stop='Critic requested no further edit';break
        instruction='\n'.join([feedback['observation'],feedback['instruction'],'Preserve: '+feedback['preserve']])
        context=input_context(history,scene,instruction,objective)
        contract=for_turn(context)+'\nInspect the supplied PNG. Verify the critic’s claim against the actual drawing and original question. Match the scope of the repair to the obstacle and remove superseded panels. Emit only supported drawing commands.'
        if protocol=='verified':contract+='\n'+(HERE/'verified-drawer.txt').read_text()
        def edit(rec,path):
            raw=[]
            with closing(stream_http('direct',context,lambda u:rec.update(usage=u),model=MODELS[drawer],
                         preview_png=image.read_bytes(),instructions_override=contract)) as stream:
                def chunks():
                    for delta in stream:
                        raw.append(delta);yield delta
                try:measure(chunks(),rec,scene=scene)
                finally:rec['raw']=''.join(raw)
            rec['sceneAfter']=scene_after(scene,rec['commands'])
            export({'commands':rec['sceneAfter']},path.with_suffix('.png'))
        p,d=attempt(folder,'draw-'+str(ix),dict(phase='drawer',model=MODELS[drawer],id=topic,condition='revision '+str(ix),
                    originalObjective=objective,prompt=instruction,context=json.loads(context),instructions=contract,
                    parentSha256=digest(image),criticism=stages[-1]['criticism'],commands=[]),edit,retry)
        if d['parentSha256']!=digest(image) or d['criticism']!=stages[-1]['criticism']:raise ValueError('Drawing inputs changed')
        if d['status']!='complete':
            stop='Drawer '+d['status'];break
        image=p.with_suffix('.png')
        stages.append(dict(id='edit-'+str(ix),run=str(p.relative_to(ROOT)),image=str(image.relative_to(ROOT)),sha=digest(image)))
        scene=d['sceneAfter'];history.append(instruction)
        if stages[-1]['sha']==stages[-2]['sha']:
            stop='Identical rendered pixels';break
    result=dict(topic=topic,title=row['title'],room='chain-'+folder.name,drawer=drawer,critic=critic,
                originalObjective=objective,protocol=protocol,stages=stages,stop=stop)
    save(folder/'chain.json',result)
    if len(stages)>1 and stages[0]['sha']!=stages[-1]['sha']:
        cases=[dict(id=role,path=s['image'],sha256=s['sha']) for role,s in zip(('draft','last'),(stages[0],stages[-1]))]
        if ((ORIGINAL_STUDY_TOPICS.index(topic) if topic in ORIGINAL_STUDY_TOPICS else list(BANK).index(topic))+ARMS.index((drawer,critic)))%2:cases.reverse()
        # One masked comparison per branch, counterbalanced across the six cells.
        path=folder/'comparison.json'
        rubric=(ROOT/'evaluation/grader/standalone.txt').read_text()+'\nAssess both against this original reader question: '+objective
        hashes=[c['sha256'] for c in cases]
        if path.exists() and read(path)['imageSha256']!=hashes:
            path=folder/('comparison-'+stages[-1]['sha'][:16]+'.json')
        if retry and path.exists() and read(path)['status']!='complete':
            path=path.with_name(path.stem+'-retry.json')
        if not path.exists():
            with deadline(125):paired_review(cases,rubric,path,readiness=True)
        pair=read(path)
        if pair['imageSha256']!=hashes:raise ValueError('Sealed comparison images changed')
        result['comparison']=str(path.relative_to(ROOT))
        save(folder/'chain.json',result)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drawer',choices=MODELS)
    parser.add_argument('critic',choices=MODELS)
    parser.add_argument('--retry',action='store_true',help='Allow one new attempt for a failed or interrupted stage')
    parser.add_argument('--protocol',choices=['baseline','verified','design'],default='baseline')
    parser.add_argument('--topics',nargs='+',choices=[k for k,r in BANK.items() if assigned_stage(r)=='development'],default=DEFAULT_TOPICS)
    args=parser.parse_args()
    if (args.drawer,args.critic) not in ARMS:parser.error('Choose a declared study arm.')
    for topic in dict.fromkeys(args.topics):chain(topic,args.drawer,args.critic,args.retry,args.protocol)
