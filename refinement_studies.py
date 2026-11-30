"""Read the frozen automated chains and open their actual figures for human follow-up."""
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
RUNS=ROOT/'evaluation/refinement/runs'

def read(path):
    return json.loads(path.read_text())

def reporting_case(room):
    if not re.fullmatch(r'chain-[A-Za-z0-9_-]{1,94}',room):
        return None
    path=RUNS/room.removeprefix('chain-')/'chain.json'
    if path.is_file():
        manifest=read(path)
        if manifest['room']==room:
            return manifest.get('dataCase')

def summary(path):
    record=read(path)
    stages=[]
    for stage in record['stages']:
        item=dict(stage)
        if 'criticism' in item:
            critic=read(ROOT/item['criticism'])
            if record.get('dataCase') and critic['imageSha256']!=item['sha']:
                raise ValueError('Critique pixels differ from the reviewed revision.')
            item['critique']=critic.get('review')
            item['criticStatus']=critic['status']
            item['criticError']=critic.get('error')
        stages.append(item)
    result=dict(record,stages=stages)
    result['failedAttempts']=[]
    for attempt in sorted(path.parent.glob('*-attempt-*.json')):
        raw=read(attempt)
        if raw['status']!='complete':
            result['failedAttempts'].append(dict(stage=attempt.stem,model=raw['model'],status=raw['status'],
                reason=raw.get('error'),elapsedMs=raw.get('elapsedMs'),completedCommands=len(raw.get('commands',[]))))
    repair=path.parent/'layout-replay.json'
    if repair.exists() and read(repair)['status']=='complete':
        result['layoutReplay']=read(repair)
    result['stepAssessments']=[]
    for check in sorted(path.parent.glob('comparison-step-*.json')):
        run=read(check)
        if run['status']=='complete':
            choice=run['review']['choice']
            result['stepAssessments'].append(dict(model=run['model'],order=run['order'],
                winner=run['order']['AB'.index(choice)] if choice in ('A','B') else 'tie',reason=run['review']['reason']))
    if 'comparison' in record:
        judgment=read(ROOT/record['comparison'])
        verdict=judgment.get('review',{})
        choice=verdict.get('choice')
        winner=judgment['order']['AB'.index(choice)] if choice in ('A','B') else choice
        result['agentAssessment']=dict(model=judgment['model'],status=judgment['status'],winner=winner,
                                       reason=verdict.get('reason'),order=judgment['order'])
    return result

def catalog():
    return [summary(p) for p in sorted(RUNS.glob('*/chain.json'))]

def review_links():
    records=[read(path) for path in sorted(RUNS.glob('*/chain.json'))]
    return [dict(id=r['room'],title=f"{r['title']} · {r['drawer'].title()} drawer / {r['critic'].title()} critic")
            for r in records]

def load_room(db,room):
    import review_studio as rooms
    path=RUNS/room.removeprefix('chain-')/'chain.json'
    if not path.is_file():return None
    data=summary(path)
    if data['room']!=room:raise ValueError('Unexpected chain room')
    if data.get('dataCase'):
        from evaluation.data_reporting import load_case
        case,_,digest=load_case(data['dataCase'])
        if data['datasetSha256']!=digest or data['originalObjective']!=case['prompt']:
            raise ValueError('Chain uses a different reporting prompt or dataset.')
    prior=None
    for stage in data['stages']:
        run=read(ROOT/stage['run'])
        if data.get('dataCase') and run['datasetSha256']!=digest:
            raise ValueError('Chain drawing uses a different dataset.')
        existing=db.execute('SELECT sha,parent FROM revisions WHERE room=? AND id=?',(room,stage['id'])).fetchone()
        if existing:
            if tuple(existing)!=(stage['sha'],prior):raise ValueError('Frozen chain revision changed')
        else:
            png=(ROOT/stage['image']).read_bytes()
            if rooms.picture(png)!=stage['sha']:raise ValueError('Chain pixels changed')
            if prior is None:
                title=f"{data['title']} · {data['drawer'].title()} drawer / {data['critic'].title()} critic"
                if data.get('protocol')=='verified':title+=' · revised guidance'
                scene={}
                for c in run['commands']:
                    if c['op']=='delete':scene.pop(c['id'],None)
                    elif c['op']=='panel':scene[c['id']]=c
                rooms.create(db,room,title,data['originalObjective'],run['model'],list(scene.values()),png)
            else:
                rooms.revision(db,room,stage['id'],prior,run['prompt'],run['model'],run['sceneAfter'],png)
        prior=stage['id']
    if data.get('layoutReplay'):
        replay=data['layoutReplay']
        if not db.execute('SELECT 1 FROM revisions WHERE room=? AND id=?',(room,'layout-replay')).fetchone():
            png=(ROOT/replay['image']).read_bytes()
            if rooms.picture(png)!=replay['sha']:raise ValueError('Replay pixels changed')
            rooms.revision(db,room,'layout-replay',replay['parent'],'Offline renderer correction to the equation layout.',
                           'Local renderer',read(ROOT/replay['source'])['sceneAfter'],png)
    return data
