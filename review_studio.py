"""Local review rooms. Revisions hold the exact pixels that their feedback refers to."""
import argparse
import base64
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sqlite3

import refinement_studies

from PIL import Image

ROOT=Path(__file__).resolve().parent
RUBRIC_DIMENSIONS=('orientation','mechanism','evidence','legibility')
SEED=ROOT/'evaluation/engineering/mechanism-networks/graph-laplacian--luna--current.json'

def token(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',value):
        raise ValueError('Invalid review identifier')
    return value

def words(value,limit):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:
        raise ValueError('Empty or oversized review field')
    return value.strip()

def picture(data):
    with Image.open(io.BytesIO(data)) as im:
        if im.format!='PNG' or im.width*im.height>25000000:
            raise ValueError('Expected a figure PNG')
        im.verify()
    return hashlib.sha256(data).hexdigest()

@contextmanager
def database():
    path=Path(os.environ.get('AUTOFIG_REVIEW_DB',ROOT/'.local/reviews.sqlite'))
    path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path,timeout=10)) as db, db:
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript("""
        CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY,title TEXT NOT NULL,prompt TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS objectives(room TEXT PRIMARY KEY REFERENCES rooms, text TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS revisions(room TEXT REFERENCES rooms,id TEXT,parent TEXT,text TEXT,model TEXT,scene TEXT,
          png BLOB,sha TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(room,id),
          FOREIGN KEY(room,parent) REFERENCES revisions(room,id));
        CREATE TABLE IF NOT EXISTS feedback(room TEXT,revision TEXT,id TEXT,kind TEXT,value TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY(room,id),FOREIGN KEY(room,revision) REFERENCES revisions(room,id));
        """)
        yield db

def revision(db,room,ident,parent,text,model,scene,image):
    if not isinstance(scene,list) or len(scene)>32 or any(not isinstance(p,dict) or p.get('op')!='panel' for p in scene):
        raise ValueError('Expected a scene of drawing panels')
    sha=picture(image)
    values=(token(room),token(ident),parent,words(text,48000),words(model,120),json.dumps(scene),image,sha)
    db.execute('INSERT OR IGNORE INTO revisions(room,id,parent,text,model,scene,png,sha) VALUES(?,?,?,?,?,?,?,?)',values)
    existing=db.execute('SELECT parent,text,model,scene,sha FROM revisions WHERE room=? AND id=?',values[:2]).fetchone()
    if tuple(existing)!=(parent,*values[3:6],sha):raise ValueError('Revision ID already used')

def create(db,room,title,prompt,model,scene,image):
    values=(token(room),words(title,180),words(prompt,48000))
    db.execute('INSERT OR IGNORE INTO rooms VALUES (?,?,?)',values)
    if tuple(db.execute('SELECT * FROM rooms WHERE id=?',(room,)).fetchone())!=values:
        raise ValueError('Review room already exists with a different prompt')
    revision(db,room,'initial',None,prompt,model,scene,image)

def pin_objective(db,room,text):
    value=words(text,48000)
    db.execute('INSERT OR IGNORE INTO objectives VALUES (?,?)',(room,value))
    if db.execute('SELECT text FROM objectives WHERE room=?',(room,)).fetchone()[0]!=value:
        raise ValueError('A different original question belongs in a new review room.')

def source_objective(path):
    """Recover the original brief even when an offline replay saved only a source pointer."""
    seen=set()
    while path not in seen:
        seen.add(path)
        record=json.loads(path.read_text())
        prompt=record.get('originalObjective') or record.get('prompt') or record.get('passage')
        if isinstance(prompt,str) and prompt.strip():
            return prompt.strip()
        if isinstance(prompt,dict) and isinstance(prompt.get('text'),str):
            return words(prompt.get('originalObjective',prompt['text']),48000)
        if record.get('mode')!='offline' or not record.get('source'):
            break
        path=(ROOT/'evaluation/engineering'/record.get('sourceBatch','runs')/record['source']
              if 'sourceBatch' in record or path.parent.name!='authors' else path.parent/record['source'])
    raise ValueError(f'No original reader question for {path}')

def register(db,room,title,path,prompt=None,parent=None,ident=None):
    source=json.loads(path.read_text())
    scene={}
    for cmd in source['commands']:
        if cmd['op']=='panel':scene[cmd['id']]=cmd
        elif cmd['op']=='delete':scene.pop(cmd['id'],None)
    text=prompt or source.get('prompt') or title
    args=(source.get('model','archived drawing'),list(scene.values()),path.with_suffix('.png').read_bytes())
    if parent:revision(db,room,ident,token(parent),text,*args)
    else:create(db,room,title,text,*args)

def get(room=None,ident=None,export=False):
    with database() as db:
        if not db.execute('SELECT 1 FROM rooms WHERE id=?',('graph-diffusion',)).fetchone():
            register(db,'graph-diffusion','Heat Diffusion on a Graph',SEED)
        pilot=ROOT/'evaluation/engineering/review-room-pilot/graph-laplacian--sol--current.json'
        if pilot.with_suffix('.png').exists() and not db.execute("SELECT 1 FROM revisions WHERE room='graph-diffusion' AND id='sol-draft'").fetchone():
            register(db,'graph-diffusion','Heat Diffusion on a Graph',pilot,
                     'Fresh Sol drawing from the same original prompt.',parent='initial',ident='sol-draft')
        if not room:return [dict(r) for r in db.execute('SELECT id,title FROM rooms ORDER BY rowid DESC')]
        room=token(room)
        chain=None
        if ident:
            row=db.execute('SELECT png FROM revisions WHERE room=? AND id=?',(room,token(ident))).fetchone()
            if not row and room.startswith('chain-'):
                refinement_studies.load_room(db,room)
                row=db.execute('SELECT png FROM revisions WHERE room=? AND id=?',(room,ident)).fetchone()
            if not row:raise ValueError('Unknown figure revision')
            return row['png']
        if room.startswith('chain-'):
            chain=refinement_studies.load_room(db,room)
        row=db.execute('SELECT * FROM rooms WHERE id=?',(room,)).fetchone()
        if not row:raise ValueError('Unknown review room')
        result=dict(row)
        if chain:result['automatedChain']=chain
        objective=db.execute('SELECT text FROM objectives WHERE room=?',(room,)).fetchone()
        result['originalObjective']=objective[0] if objective else result['prompt']
        columns='id,parent,text,model,scene,sha,created'+(',png' if export else '')
        result['revisions']=[]
        for item in db.execute('SELECT '+columns+' FROM revisions WHERE room=? ORDER BY rowid',(room,)):
            r=dict(item);r['scene']=json.loads(r['scene'])
            if export:r['png']=base64.b64encode(r['png']).decode()
            result['revisions'].append(r)
        result['feedback']=[dict(r) for r in db.execute('SELECT revision,id,kind,value,created FROM feedback WHERE room=? ORDER BY rowid',(room,))]
        if not export:
            # Bind the question to the archived pair, so a later edit never inherits it.
            revisions={r['id']: r for r in result['revisions']}
            questions={}
            for manifest in (ROOT/'evaluation/grader').glob('*/manifest.json'):
                queue=manifest.with_name('queue.json')
                if not queue.is_file():
                    continue
                entries={e['room']: e for e in json.loads(queue.read_bytes())}
                if room not in entries:
                    continue
                for item in json.loads(manifest.read_bytes()):
                    if item.get('room') != room or not item.get('readerQuestion'):
                        continue
                    child=revisions.get(item['revision'])
                    parent=revisions.get(child['parent']) if child else None
                    hashes=[im['sha256'] for im in entries[room]['images']]
                    if parent and hashes==[parent['sha'], child['sha']]:
                        questions[child['id']]=item['readerQuestion']
            if questions:
                result['comparisonQuestions']=questions
        result['schema']='autofig.reader-room.v1'
        return result

def post(action,data):
    room=token(data['room'])
    with database() as db:
        if action=='create':
            create(db,room,data['title'],data['prompt'],data['model'],data['scene'],base64.b64decode(data['png'],validate=True))
            pin_objective(db,room,data.get('originalObjective',data['prompt']))
        elif action=='revision':
            revision(db,room,data['id'],token(data['parent']),data['text'],data['model'],data['scene'],base64.b64decode(data['png'],validate=True))
        elif action=='feedback':
            kind=data['kind'];v=words(data['value'],12000)
            if kind in RUBRIC_DIMENSIONS:
                if v not in ('0','1','2','3','clear'):raise ValueError('Expected score 0–3')
            elif kind in ('critic-helpfulness','chain-outcome'):
                chain=refinement_studies.load_room(db,room) if room.startswith('chain-') else None
                stages=chain['stages'] if chain else []
                ids=([s['id'] for s in stages if s.get('critique')] if kind=='critic-helpfulness' else [s['id'] for s in stages[-1:]])
                allowed=('useful','mixed','misguided','clear') if kind=='critic-helpfulness' else ('better','similar','worse','clear')
                if data['revision'] not in ids or v not in allowed:raise ValueError('Invalid chain assessment')
            elif kind=='decision':
                if v not in ('slide-ready','revise','clear'):raise ValueError('Unknown slide decision')
            elif kind in ('scope','preference'):
                row=db.execute('SELECT parent FROM revisions WHERE room=? AND id=?',(room,data['revision'])).fetchone()
                allowed=('different-question','clear') if kind=='scope' else ('current','parent','tie','neither','clear')
                if v not in allowed or not row or row['parent'] is None:
                    raise ValueError('Invalid comparison or missing parent revision')
            elif kind not in ('comment','request'):raise ValueError('Unknown feedback type')
            values=(room,token(data['revision']),token(data['id']),kind,v)
            db.execute('INSERT OR IGNORE INTO feedback(room,revision,id,kind,value,created) VALUES (?,?,?,?,?,?)',
                       (*values,datetime.now(timezone.utc).isoformat()))
            if tuple(db.execute('SELECT room,revision,id,kind,value FROM feedback WHERE room=? AND id=?',(room,values[2])).fetchone())!=values:
                raise ValueError('Feedback ID already used')
        else:raise ValueError('Unknown review operation')
    return {'saved':True}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--id',required=True)
    parser.add_argument('--title',required=True)
    parser.add_argument('--prompt')
    args=parser.parse_args()
    with database() as db:register(db,args.id,args.title,args.run,args.prompt)
    print('http://127.0.0.1:'+os.getenv('PORT','8765')+'/review.html?room='+args.id)
