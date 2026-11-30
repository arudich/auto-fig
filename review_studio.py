"""Local review rooms. Revisions hold the exact pixels that their feedback refers to."""
import argparse
import base64
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sqlite3

import refinement_studies
from evaluation import data_reporting

from PIL import Image

ROOT=Path(__file__).resolve().parent
RUBRIC_DIMENSIONS=('orientation','mechanism','evidence','legibility')
DRAWING_MODE='compact'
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
        CREATE TABLE IF NOT EXISTS review_intake(room TEXT PRIMARY KEY REFERENCES rooms, generation INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS objectives(room TEXT PRIMARY KEY REFERENCES rooms, text TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS revisions(room TEXT REFERENCES rooms,id TEXT,parent TEXT,text TEXT,model TEXT,scene TEXT,
          png BLOB,sha TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(room,id),
          FOREIGN KEY(room,parent) REFERENCES revisions(room,id));
        CREATE TABLE IF NOT EXISTS feedback(room TEXT,revision TEXT,id TEXT,kind TEXT,value TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY(room,id),FOREIGN KEY(room,revision) REFERENCES revisions(room,id));
        CREATE TABLE IF NOT EXISTS studio_draws(id TEXT PRIMARY KEY,room TEXT NOT NULL,model TEXT NOT NULL,
          prompt TEXT NOT NULL,started TEXT DEFAULT CURRENT_TIMESTAMP,stream TEXT,result TEXT);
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

@lru_cache(maxsize=128)
def vector_signatures(encoded):
    from xml.etree import ElementTree as ET
    from vector_panel import vector
    rendered=vector(json.loads(encoded))
    root=ET.fromstring(rendered)
    for element in root.iter('{http://www.w3.org/2000/svg}text'):
        element.text=''
    return hashlib.sha256(rendered.encode()).digest(),hashlib.sha256(ET.tostring(root)).digest()


def edit_extent(before,after):
    """Compare the actual panel specifications; a changed body is not a quality judgment."""
    if before==after:return 'unchanged'
    captions={'headline','title','key','titleRole'}
    def without(scene,keys):return [{k:v for k,v in p.items() if k not in keys} for p in scene]
    if without(before,captions)==without(after,captions):return 'captions'
    if without(before,captions|{'appearance'})==without(after,captions|{'appearance'}):return 'appearance'
    # Compare the drawn marks of changed custom programs; labels can be inside the
    # artwork itself. Unknown layouts conservatively retain the general body label.
    a,b=without(before,captions),without(after,captions)
    if len(a)==len(b):
        changed_text=False
        for old,new in zip(a,b):
            if old==new:continue
            if old.get('kind')!='vector' or without([old],{'program','data'})!=without([new],{'program','data'}):return 'body'
            try:
                left,right=(vector_signatures(json.dumps({k:p[k] for k in ('program','data','height') if k in p},
                                                            sort_keys=True)) for p in (old,new))
            except (TypeError,ValueError):return 'body'
            if left[1]!=right[1]:return 'body'
            changed_text|=left[0]!=right[0]
        if changed_text:return 'labels'
        return 'same artwork'
    return 'body'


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
        case = data_reporting.case_for_room(room)
        report = None
        if case:
            spec, _, file, report = data_reporting.review_case(case)
            if not room.startswith('chain-') and not db.execute('SELECT 1 FROM rooms WHERE id=?',(room,)).fetchone():
                register(db,room,spec['title'],file,spec['prompt'])
                pin_objective(db,room,spec['prompt'])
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
            if chain and report:
                report.update(draftNote='Fresh Compact draw')
        row=db.execute('SELECT * FROM rooms WHERE id=?',(room,)).fetchone()
        if not row:raise ValueError('Unknown review room')
        result=dict(row)
        result['drawingMode']=DRAWING_MODE
        if report:
            result['dataCase']=report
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
            result['editExtents']={r['id']:edit_extent(revisions[r['parent']]['scene'],r['scene']) for r in revisions.values() if r['parent']}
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
        events=result['feedback']
        result['feedback']=[e for e in events if not e['kind'].startswith('machine-')]
        machine=[e for e in events if e['kind'].startswith('machine-')]
        if machine:result['machineEvents']=machine
        result['schema']='autofig.reader-room.v1'
        return result

def technical_event(db,room,revision_id,request,phase,detail):
    """Append machine telemetry separately from reader judgments in the event stream."""
    event='machine-'+hashlib.sha256((request+'/'+phase).encode()).hexdigest()
    payload=json.dumps(dict(request=request, **detail),ensure_ascii=False)
    row=db.execute('INSERT OR IGNORE INTO feedback(room,revision,id,kind,value,created) VALUES(?,?,?,?,?,?)',
               (room,revision_id,event,'machine-'+phase,payload,datetime.now(timezone.utc).isoformat()))
    return bool(row.rowcount)


def dirty(db,room):
    db.execute('INSERT INTO review_intake VALUES(?,1) ON CONFLICT(room) DO UPDATE SET generation=generation+1',(room,))


def attempt_end(db,room,request,state,detail,layout_context=''):
    request=token(request)
    row=db.execute("SELECT revision FROM feedback WHERE room=? AND id=? AND kind='request'",(room,request)).fetchone()
    if not row:raise ValueError('Missing parent request for this draw outcome.')
    if state not in ('failed','no-change','saved','partial'):raise ValueError('Unknown draw outcome.')
    return technical_event(db,room,row[0],request,'draw-end',draw_result(state,detail,layout_context))


def draw_result(state,detail,layout_context=''):
    result=dict(state=state,detail=words(detail,2000))
    if layout_context:
        result['layoutContext']=words(layout_context,12000)
    return result


def begin_draw(ident,room,model,prompt):
    with database() as db:
        inserted=db.execute('INSERT OR IGNORE INTO studio_draws(id,room,model,prompt) VALUES(?,?,?,?)',
                            (token(ident),token(room),words(model,120),words(prompt,12000)))
        if not inserted.rowcount:
            raise ValueError('This draw request already started. Retry from the saved prompt.')


def end_draw_stream(ident,state,error,events,usage):
    result=dict(state=state,events=events,usage=usage)
    if error:
        result['error']=error[:1800]
    with database() as db:
        db.execute('UPDATE studio_draws SET stream=? WHERE id=?',
                   (json.dumps(result),ident))


def finish_draw(db,room,ident,result,*,saved=False):
    # A saved image is authoritative even if a client lost its save response.
    allowed='' if saved else ' AND result IS NULL'
    db.execute('UPDATE studio_draws SET result=? WHERE room=? AND id=?'+allowed,
               (json.dumps(result),room,token(ident)))


def stream_error(room,request,reason):
    """A stream failure can still have a usable, separately saved partial revision."""
    with database() as db:
        row=db.execute("SELECT revision FROM feedback WHERE room=? AND id=? AND kind='request'",(room,request)).fetchone()
        if row:
            technical_event(db,room,row[0],request,'stream-error',dict(state='failed',detail=reason[:1800]))
            dirty(db,room)


def retitle(room,parent,ident):
    """Apply the recorded editorial suggestion as an auditable child, preserving the drawing."""
    from tempfile import TemporaryDirectory
    from export_trial import export as export_png
    from title_review import headline
    with database() as db:
        row=db.execute('SELECT scene,sha FROM revisions WHERE room=? AND id=?',(room,parent)).fetchone()
        audits=db.execute("SELECT value FROM feedback WHERE room=? AND revision=? AND kind='machine-title-end' ORDER BY rowid DESC",
                          (room,parent))
        audit=next((json.loads(value) for (value,) in audits),None)
        if not row or not audit or audit.get('review',{}).get('verdict')!='revise' or row['sha']!=audit['sha256']:raise ValueError('No verified headline suggestion for this revision.')
        scene=json.loads(row['scene'])
        fallback=db.execute('SELECT title FROM rooms WHERE id=?',(room,)).fetchone()[0]
    old=headline(scene,fallback)
    new=words(audit['review']['replacement'],120)
    if not new or old==new or not scene:raise ValueError('No changed headline.')
    panel=next((p for p in scene if p.get('headline')),scene[0])
    panel['headline']=new
    if panel.get('title')==old:panel['title']=new
    with TemporaryDirectory() as tmp:
        png=Path(tmp)/'figure.png'
        export_png(dict(commands=scene),png)
        with database() as db:
            revision(db,room,ident,parent,'Apply the headline suggestion: '+new,'Local headline edit',scene,png.read_bytes())
            dirty(db,room)
    return {'saved':True,'headline':new}


def suggest_visual_edit(room, ident, focus, model=None):
    """Read the exact revision with an optional reader question; keep proposals separate from grades."""
    from time import monotonic
    import visual_review
    if not isinstance(focus,str) or len(focus)>12000:
        raise ValueError('A review focus must fit in the feedback field.')
    model=model or visual_review.DEFAULT_MODEL
    if model not in visual_review.MODELS:raise ValueError('Unknown visual reviewer.')
    focus=focus.strip()
    with database() as db:
        row=db.execute('SELECT r.png,r.sha,COALESCE(o.text,m.prompt) AS objective FROM revisions r '
                       'JOIN rooms m ON m.id=r.room LEFT JOIN objectives o ON o.room=m.id WHERE r.room=? AND r.id=?',
                       (room,ident)).fetchone()
        if not row:raise ValueError('Unknown revision.')
        signature=hashlib.sha256(json.dumps([ident,row['sha'],row['objective'],focus,model,
                                             visual_review.instructions(),visual_review.REVIEW_FORMAT]).encode()).hexdigest()
        db.execute('BEGIN IMMEDIATE')
        prior=db.execute("SELECT kind,value,created FROM feedback WHERE room=? AND revision=? "
                         "AND kind IN ('machine-design-start','machine-design-end') ORDER BY rowid DESC",(room,ident))
        previous=next(((r,json.loads(r['value'])) for r in prior if json.loads(r['value']).get('signature')==signature),None)
        request=signature
        if previous:
            event,old=previous
            if old.get('status')=='complete':return old
            if event['kind']=='machine-design-start' and (datetime.now(timezone.utc)-datetime.fromisoformat(event['created'])).total_seconds()<240:
                return dict(status='pending')
            request=hashlib.sha256((old['request']+'-retry').encode()).hexdigest()
        record=dict(signature=signature,model=model,focus=focus,sha256=row['sha'])
        technical_event(db,room,ident,request,'design-start',record)
        dirty(db,room)
    start=monotonic()
    try:
        record['review']=visual_review.review(row['objective'],row['png'],focus,record,model=model,structured=True)
        record['status']='complete'
    except Exception as error:
        record.update(status='failed',error=str(error)[:1600])
    record['elapsedMs']=round(1000*(monotonic()-start))
    with database() as db:
        technical_event(db,room,ident,request,'design-end',record)
        dirty(db,room)
    return record


def check_title(room,ident):
    from providers import DEFAULT_MODEL
    from title_review import headline,review,RULE
    from time import monotonic
    with database() as db:
        row=db.execute('SELECT r.scene,r.sha,m.title,COALESCE(o.text,m.prompt) AS objective FROM revisions r '
                       'JOIN rooms m ON m.id=r.room LEFT JOIN objectives o ON o.room=m.id WHERE r.room=? AND r.id=?',
                       (room,ident)).fetchone()
        if not row:raise ValueError('Unknown revision.')
        title=headline(json.loads(row['scene']),row['title'])
        audit=hashlib.sha256(json.dumps([ident,row['sha'],row['objective'],title,RULE,DEFAULT_MODEL]).encode()).hexdigest()
        if not technical_event(db,room,ident,audit,'title-start',dict(model=DEFAULT_MODEL,title=title)):
            return {'requested':False}
        dirty(db,room)
    record=dict(title=title,sha256=row['sha'])
    started=monotonic()
    try:
        record.update(review=review(row['objective'],title,record,model=DEFAULT_MODEL),status='complete')
    except Exception as error:
        record.update(status='failed',error=str(error)[:1600])
    record['elapsedMs']=round((monotonic()-started)*1000)
    with database() as db:
        technical_event(db,room,ident,audit,'title-end',record)
        dirty(db,room)
    return {'requested':True,'result':record}


def post(action,data):
    room=token(data['room'])
    with database() as db:
        if action=='create':
            create(db,room,data['title'],data['prompt'],data['model'],data['scene'],base64.b64decode(data['png'],validate=True))
            pin_objective(db,room,data.get('originalObjective',data['prompt']))
            if data.get('partialReason'):
                result=draw_result('partial','Partial figure saved. '+words(data['partialReason'],1700),
                                   data.get('layoutContext',''))
                technical_event(db,room,'initial','initial','draw-end',
                                result)
            else:
                result=draw_result('saved','Figure saved.')
            finish_draw(db,room,room,result,saved=True)
        elif action=='revision':
            revision(db,room,data['id'],token(data['parent']),data['text'],data['model'],data['scene'],base64.b64decode(data['png'],validate=True))
            reason=data.get('partialReason')
            result=draw_result('partial' if reason else 'saved',
                               'Partial revision saved. '+words(reason,1700) if reason else 'Figure saved.',
                               data.get('layoutContext',''))
            if db.execute("SELECT 1 FROM feedback WHERE room=? AND id=? AND kind='request'",(room,data['id'])).fetchone():
                attempt_end(db,room,data['id'],result['state'],result['detail'],result.get('layoutContext',''))
            finish_draw(db,room,data['id'],result,saved=True)
        elif action=='draw-outcome':
            if data['state'] not in ('failed','no-change'):raise ValueError('Invalid client draw status.')
            result=draw_result(data['state'],data['detail'],data.get('layoutContext',''))
            finish_draw(db,room,data['id'],result)
            if data.get('first') is True and room==data['id']:
                return {'saved':True}
            attempt_end(db,room,data['id'],data['state'],data['detail'],data.get('layoutContext',''))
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
            if kind in ('comment','request') and data.get('suggestions'):
                refs=data['suggestions']
                if not isinstance(refs,list) or len(refs)>20:raise ValueError('Invalid suggestion references.')
                reader_words=v
                for ref in refs:
                    saved=db.execute("SELECT value FROM feedback WHERE room=? AND id=? AND kind='machine-design-end'",(room,token(ref))).fetchone()
                    if not saved:raise ValueError('Unknown visual suggestion.')
                    suggestion=json.loads(saved[0])['review']
                    addition=suggestion['instruction']+'\nPreserve: '+suggestion['preserve']
                    # User-edited machine prose cannot be reliably attributed word by word.
                    reader_words=reader_words.replace(addition,'',1) if addition in reader_words else ''
                technical_event(db,room,values[1],values[2],'suggestion-used',dict(sources=refs,readerText=reader_words.strip()))
            if kind=='request' and data.get('model'):
                detail = dict(model=words(data['model'],120),drawingMode=DRAWING_MODE)
                case = data_reporting.case_for_room(room)
                if case:
                    report = data_reporting.review_case(case)[-1]
                    detail.update(dataCase=case, datasetSha256=report['datasetSha256'])
                technical_event(db,room,values[1],values[2],'draw-start',detail)
        else:raise ValueError('Unknown review operation')
        dirty(db,room)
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
