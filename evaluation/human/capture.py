"""Import the human side of Auto Fig conversations and explicitly selected historical image evidence."""
import argparse
import hashlib
import json
from pathlib import Path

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
