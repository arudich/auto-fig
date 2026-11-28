"""Replay an ambiguous follow-up at its original branch boundary with the current harness."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sys
import time
import quickjs
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'evaluation/engineering')]
from harness import input_context,for_turn
from pilot import deadline,MODELS
from providers import stream_http
from evaluation.refinement.chains import scene_after
from export_trial import export
from trial import measure

def run():
    room=json.loads((ROOT/'evaluation/human/reader-rooms/pulse-alignment.json').read_bytes())
    data={k:room[k] for k in ('revisions','feedback')}
    current='2f748a83-6362-40e0-9b13-876608199434'
    index=next(i for i,e in enumerate(data['feedback']) if e['id']==current)
    event=data['feedback'][index]
    data['feedback']=data['feedback'][:index+1]
    revisions={r['id']:r for r in room['revisions']}
    parent=revisions[event['revision']]
    path=[parent]
    while path[0]['parent']:path.insert(0,revisions[path[0]['parent']])
    data['revisions']=path
    ctx=quickjs.Context()
    ctx.eval((ROOT/'web/review-context.js').read_text().replace('export function','function'))
    recent=json.loads(ctx.eval('JSON.stringify(revisionContext('+json.dumps(data)+','+json.dumps(path)+','+json.dumps(current)+'))'))
    image=(ROOT/'evaluation/human/reader-rooms/images'/(parent['sha']+'.png')).read_bytes()
    if hashlib.sha256(image).hexdigest()!=parent['sha']:raise ValueError('Archived parent changed')
    context=input_context(recent,parent['scene'],event['value'],room['originalObjective'])
    contract=for_turn(context)
    out=HERE/'matched-filter--luna--restored.json'
    record=dict(id='matched-filter',model=MODELS['luna'],condition='restored review context',status='running',
                originalObjective=room['originalObjective'],prompt=event['value'],context=json.loads(context),
                instructions=contract,parentSha256=parent['sha'],sourceEvent=current,commands=[])
    with out.open('x') as f:json.dump(record,f)
    started=time.monotonic()
    raw=[]
    try:
        with deadline(95),closing(stream_http('direct',context,lambda u:record.update(usage=u),model=record['model'],
                                preview_png=image,instructions_override=contract)) as stream:
            def chunks():
                for delta in stream:raw.append(delta);yield delta
            measure(chunks(),record,scene=parent['scene'])
        record['sceneAfter']=scene_after(parent['scene'],record['commands'])
        if record['sceneAfter']==parent['scene']:raise ValueError('No scene change')
        export({'commands':record['sceneAfter']},out.with_suffix('.png'),layout=record.setdefault('layout',{}))
        record['status']='complete'
    except Exception as error:record.update(status='failed',error=str(error))
    finally:
        record.update(rawOutput=''.join(raw),elapsedMs=round(1000*(time.monotonic()-started)))
        tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n');tmp.replace(out)

def replay():
    source=HERE/'matched-filter--luna--restored.json'
    live=json.loads(source.read_bytes())
    room=json.loads((ROOT/'evaluation/human/reader-rooms/pulse-alignment.json').read_bytes())
    parent=next(r for r in room['revisions'] if r['sha']==live['parentSha256'])
    folder=HERE.parent/'title-retry-recovery'
    folder.mkdir(exist_ok=True)
    record=dict(mode='offline',id=live['id'],source=source.name,sourceBatch=HERE.name,commands=[])
    try:
        measure([live['rawOutput']],record,scene=parent['scene'])
    except ValueError as error:
        record.update(status='partial',error=str(error))
    if record.get('status')!='partial' or record['commands']!=live['commands']:
        raise ValueError('Replay does not match the observed valid prefix.')
    export({'commands':scene_after(parent['scene'],record['commands'])},folder/source.with_suffix('.png').name,
           layout=record.setdefault('layout',{}))
    (folder/source.name).write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    if sys.argv[1:]==['--replay']:replay()
    else:run()
