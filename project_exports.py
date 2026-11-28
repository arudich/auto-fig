"""Receive shared artifacts in the project and track their engineering follow-up."""
import argparse
import base64
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from io import BytesIO
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile
from PIL import Image

import review_studio
from evaluation.human import capture, ledger

ROOT=Path(__file__).resolve().parent
DEST=ROOT/'exports'
EXT={'review':'json','comparison':'json','run':'json','png':'png','svg':'svg'}

def encoded(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()

def atomic(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        try:
            tmp.write(raw);tmp.flush();os.fsync(tmp.fileno())
        except BaseException:
            Path(tmp.name).unlink(missing_ok=True)
            raise
    Path(tmp.name).replace(path)

@contextmanager
def locked():
    DEST.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DEST/'.intake-lock.sqlite',timeout=45)
    try:
        db.execute('BEGIN IMMEDIATE')
        yield
    finally:
        db.close()

def index():
    path=DEST/'index.json'
    return json.loads(path.read_text()) if path.exists() else {}

def checkpoint(items):
    atomic(DEST/'index.json',encoded(items))

def now():
    return datetime.now(timezone.utc).isoformat()

def identity(kind,raw):
    if kind not in EXT:raise ValueError('Unknown export format')
    data=None
    if EXT[kind]=='json':
        data=json.loads(raw)
        if not isinstance(data,dict):raise ValueError('Expected an export object')
        if kind=='review' and data.get('schema')!='autofig.reader-room.v1':raise ValueError('Expected a review export')
        if kind=='comparison':
            conv=data.get('conversation')
            if data.get('schema')!='autofig.comparison.v1' or not isinstance(conv,dict) or not isinstance(conv.get('branches'),list) or not all(isinstance(b,dict) for b in conv['branches']):
                raise ValueError('Expected a comparison export')
        if kind=='run' and (data.get('version')!=1 or not isinstance(data.get('run'),dict) or not isinstance(data['run'].get('entries'),list)):raise ValueError('Expected a run export')
        fingerprint=encoded({k:v for k,v in data.items() if not (kind=='comparison' and k=='exportedAt')})
    else:
        fingerprint=raw
        if kind=='png':
            with Image.open(BytesIO(raw)) as img:
                if img.format!='PNG':raise ValueError('Expected a PNG figure')
                img.verify()
    return sha256(kind.encode()+b'\0'+fingerprint).hexdigest()

def receive(kind,title,raw):
    digest=identity(kind,raw)
    slug=re.sub(r'[^\w-]+','-',title,flags=re.ASCII).strip('-')[:70] or kind
    with locked():
        items=index()
        if digest not in items:
            relative=Path(kind)/(slug+'--'+digest[:16]+'.'+EXT[kind])
            atomic(DEST/relative,raw)
            items[digest]=dict(kind=kind,path=relative.as_posix(),received=now(),intake='pending',followup='new')
            checkpoint(items)
        process_one(items,digest)
        entry=items[digest]
        return dict(id=digest,path='exports/'+entry['path'],intake=entry['intake'],followup=entry['followup'],
                    **({'error':entry['error']} if 'error' in entry else {}))

def process_one(items,key):
    row=items[key]
    if row['intake']=='indexed':return
    try:
        data_path=DEST/row['path']
        if row['kind']=='review':
            data=json.loads(data_path.read_text())
            room=review_studio.token(data['id'])
            existing=capture.HERE/'reader-rooms'/(room+'.json')
            older=False
            if existing.exists():
                prior=json.loads(existing.read_text())
                revisions=[{k:v for k,v in r.items() if k!='png'} for r in data['revisions']]
                current=dict(data,revisions=revisions)
                fields=('revisions','feedback','machineEvents')
                older=(all(current.get(k,[])==prior.get(k,[])[:len(current.get(k,[]))] for k in fields)
                       and any(len(current.get(k,[]))<len(prior.get(k,[])) for k in fields))
            if not older:capture.import_reader_room(data)
            ledger.publish()
            row['room']=room
            row['events']=len(data['feedback'])
        elif row['kind']=='comparison':
            conv=json.loads(data_path.read_text())['conversation']
            row['conversation']=conv['id']
            row['preferredTurns']={b['model']:b['preferredTurn'] for b in conv['branches'] if b.get('preferredTurn')}
        elif row['kind']=='run':
            row['passages']=len(json.loads(data_path.read_text())['run']['entries'])
        row['intake']='indexed'
        row.pop('error',None)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        row.update(intake='pending',error=str(exc))
    checkpoint(items)

def sync_reviews(room=None):
    """Refresh the canonical, deduplicated review archive without minting a full export per comment."""
    with locked():
        with review_studio.database() as db:
            rows=db.execute('SELECT room,generation FROM review_intake'+(' WHERE room=?' if room else ''),
                        (room,) if room else ()).fetchall()
        for name,generation in rows:
            data=review_studio.get(name,export=True)
            capture.import_reader_room(data)
        if rows:
            ledger.publish()
            with review_studio.database() as db:
                db.executemany('DELETE FROM review_intake WHERE room=? AND generation=?',rows)


def pending():
    sync_reviews()
    with locked():
        items=index()
        # A process can stop between writing the immutable artifact and its receipt.
        known={r['path'] for r in items.values()}
        for kind,ext in EXT.items():
            for path in (DEST/kind).glob('*--*.'+ext):
                relative=path.relative_to(DEST).as_posix()
                if relative in known:continue
                digest=identity(kind,path.read_bytes())
                if path.stem.endswith('--'+digest[:16]) and digest not in items:
                    items[digest]=dict(kind=kind,path=relative,received=now(),intake='pending',followup='new')
        for key in sorted(items,key=lambda key:items[key]['received']):process_one(items,key)
        return {key:r for key,r in items.items() if r['followup']=='new'}

def handled(key,note):
    if not note.strip():raise ValueError('Record how this export was used')
    with locked():
        items=index()
        if items[key]['intake']!='indexed':raise ValueError('Import the artifact before closing follow-up')
        items[key].update(followup='handled',handled=now(),outcome=note.strip())
        checkpoint(items)

def from_web(data):
    kind=data['kind']
    if kind=='review':
        room=review_studio.get(review_studio.token(data['room']),export=True)
        return receive(kind,room['id'],encoded(room))
    title=data['title']
    if not isinstance(title,str):raise ValueError('Missing export title')
    if kind=='png':raw=base64.b64decode(data['base64'],validate=True)
    elif kind=='svg':raw=data['svg'].encode()
    elif kind in ('comparison','run'):raw=encoded(data['payload'])
    else:raise ValueError('Unknown export format')
    return receive(kind,title,raw)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('pending')
    imp=sub.add_parser('import');imp.add_argument('kind',choices=EXT);imp.add_argument('file',type=Path)
    mark=sub.add_parser('handled');mark.add_argument('id');mark.add_argument('note')
    args=parser.parse_args()
    if args.action=='pending':print(json.dumps(pending(),indent=2))
    elif args.action=='handled':handled(args.id,args.note)
    else:print(json.dumps(receive(args.kind,args.file.stem,args.file.read_bytes()),indent=2))
