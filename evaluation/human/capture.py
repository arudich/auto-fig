"""Import the human side of Auto Fig conversations and explicitly selected historical image evidence."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIRST='01a21ef9-525f-79b3-89af-453022ae3440'

def save(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

def snapshot(key, path):
    """Keep the reviewed PNG intact even when its working path is overwritten."""
    from PIL import Image
    with Image.open(path) as im:
        if im.format!='PNG':
            raise ValueError('Expected the PNG presented to the reader')
        width,height=im.size
        im.verify()
    data=path.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    dest=HERE/'images'/(digest+'.png')
    registry=HERE/'evidence.json'
    evidence=json.loads(registry.read_text())
    if key in evidence and evidence[key]['sha256']!=digest:
        raise ValueError('This evidence ID already identifies a different image.')
    if dest.exists() and dest.read_bytes()!=data:
        raise ValueError('Stored snapshot differs from its digest')
    if key not in evidence:
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        evidence[key]=dict(path=str(dest.relative_to(ROOT)),kind='reviewed PNG snapshot',
                           sha256=digest,width=width,height=height)
        save(registry,evidence)

def capture(path):
    with path.open() as f:
        meta=json.loads(next(f))['payload']
        if Path(meta.get('cwd',''))!=ROOT or isinstance(meta.get('source'),dict):
            return
        thread=meta['id']
        index=0
        rows=[]
        for line in f:
            if not line.endswith('\n'):
                break  # A live session can still be writing its newest event.
            d=json.loads(line)
            if d.get('type')!='response_item':
                continue
            v=d['payload']
            if v.get('role')!='user':
                continue
            index+=1
            text='\n'.join(x['text'] for x in v['content'] if x.get('type')=='input_text').strip()
            if not text or text.startswith(('<external_','<environment_context>','# AGENTS.md instructions','<turn_aborted>')):
                continue
            if text.startswith('<send_user_message_question_reply>'):
                text='\n'.join(r['answer'] for r in json.loads(text.split('>',1)[1].split('</',1)[0]))
            if text.startswith('# Files mentioned by the user:') and '## My request:' in text:
                text=text.split('## My request:',1)[1].strip()
            # The IDE attaches file paths and image placeholders after the human text.
            text=text.split('\n<image name=',1)[0].rstrip()
            key=f'T{index:03}' if thread==FIRST else f'{thread}-{index:03}'
            rows.append(dict(id=key,thread=thread,time=d['timestamp'],text=text))
    if rows:
        destination=HERE/'transcripts'/(thread+'.jsonl')
        destination.parent.mkdir(parents=True,exist_ok=True)
        prior=[json.loads(line) for line in destination.read_text().splitlines()] if destination.exists() else []
        if prior != rows[:len(prior)]:
            raise ValueError('Transcript diverged; preserve existing human evidence.')
        destination.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))

def import_export(path):
    data=json.loads(path.read_text())
    if data.get('schema')=='autofig.reader-room.v1':
        import_reader_room(data)
        return
    conversation=data['conversation']
    messages={}
    branches=[]
    for branch in conversation['branches']:
        turns=[]
        previous=None
        for turn in branch['turns']:
            batch=turn.get('batch') or turn['id']
            msg=messages.setdefault(batch,dict(id=batch,text=turn['input'],targets=[]))
            if msg['text']!=turn['input']:
                raise ValueError('Unexpected different text in shared batch')
            msg['targets'].append(dict(model=branch['model'],turn=turn['id'],previousTurn=previous))
            turns.append({k:turn[k] for k in ('id','created','state','sceneBefore','sceneAfter') if k in turn})
            previous=turn['id']
        branches.append(dict(model=branch['model'],preferredTurn=branch['preferredTurn'],turns=turns,
                             **{k:branch[k] for k in ('finalSvg','preferredSvg') if k in branch}))
    save(HERE/'studio'/(conversation['id']+'.json'),dict(title=conversation['title'],exportedAt=data.get('exportedAt'),sourceFile=path.name,
         sourceSha256=hashlib.sha256(path.read_bytes()).hexdigest(),messages=list(messages.values()),branches=branches))

def import_reader_room(data):
    from io import BytesIO
    from PIL import Image
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',data['id']):
        raise ValueError('Invalid review room ID')
    folder=HERE/'reader-rooms'
    dest=folder/(data['id']+'.json')
    archive={key:data[key] for key in ('schema','id','title','prompt','feedback')}
    if data.get('automatedChain'):
        archive['automatedChain']=data['automatedChain']
    if data.get('originalObjective'):
        archive['originalObjective']=data['originalObjective']
    archive['revisions']=[]
    pictures={}
    for revision in data['revisions']:
        image=base64.b64decode(revision['png'],validate=True)
        digest=hashlib.sha256(image).hexdigest()
        if digest!=revision['sha']:raise ValueError('Changed review image')
        with Image.open(BytesIO(image)) as im:
            if im.format!='PNG':raise ValueError('Expected review PNG')
            im.verify()
        pictures[digest]=image
        archive['revisions'].append({k:v for k,v in revision.items() if k!='png'})
    if dest.exists():
        prior=json.loads(dest.read_text())
        for key in ('revisions','feedback'):
            if prior[key]!=archive[key][:len(prior[key])]:raise ValueError('Historical review data diverged')
    (folder/'images').mkdir(parents=True,exist_ok=True)
    for digest,image in pictures.items():
        png=folder/'images'/(digest+'.png')
        if not png.exists():png.write_bytes(image)
    save(dest,archive)
    revisions={r['id']:r for r in archive['revisions']}
    for event in archive['feedback']:
        if event['kind']!='request':continue
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',event['id']):raise ValueError('Invalid revision request ID')
        version=revisions.get(event['id'])
        save(folder/'turns'/data['id']/(event['id']+'.json'),dict(room=data['id'],title=data['title'],
            parent=event['revision'],event=event['id'],text=event['value'],created=event['created'],
            model=version['model'] if version else None,imageSha256=version['sha'] if version else None))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',type=Path,action='append',default=[])
    parser.add_argument('--session',type=Path,action='append')
    parser.add_argument('--snapshot',nargs=2,metavar=('EVIDENCE_ID','PNG'))
    args=parser.parse_args()
    codex=Path.home()/'.codex'
    sessions=args.session if args.session is not None else [
        path for folder in ('sessions','archived_sessions') for path in sorted((codex/folder).rglob('*.jsonl'))]
    for path in sessions:
        capture(path)
    for path in args.export:
        import_export(path)
    if args.snapshot:
        snapshot(args.snapshot[0],Path(args.snapshot[1]))
