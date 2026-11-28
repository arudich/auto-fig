"""Mask the conditions for engineering inspection, then join locked grades to trials."""
import argparse
import csv
import hashlib
import json
import secrets
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
ENG=HERE.parent/'engineering'
BATCH='drawer-memory'
TRIALS=ENG/BATCH
PACKET=HERE.parents[1]/'.local/drawer-memory-grading'
FIELDS=['batch','topic','model','condition','fidelity_0_2','evidence_0_2','legibility_0_2',
        'first_panel_ms','complete_ms','stream_status','png','review']

def specimens():
    published=HERE/'grading-key.json'
    local=PACKET/'key.json'
    if published.is_file():return json.loads(published.read_text())
    return json.loads(local.read_text())

def prepare():
    PACKET.mkdir(parents=True,exist_ok=True)
    trials=[p.name for p in TRIALS.glob('*--luna--*.json') if not p.name.startswith('union-find--')]
    if len(trials)!=8 or any(json.loads((TRIALS/t).read_text()).get('status')=='running' for t in trials):
        raise ValueError('Require all eight completed evaluation attempts')
    key=PACKET/'key.json'
    if not key.exists() and not (HERE/'grading-key.json').exists():
        secrets.SystemRandom().shuffle(trials)
        entries=[]
        for name in trials:
            path=TRIALS/name
            png=path.with_suffix('.png')
            source=png if png.is_file() else path
            entries.append(dict(name=name,sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
        key.write_text(json.dumps(entries,indent=2)+'\n')
    for i,entry in enumerate(specimens(),1):
        name=entry['name']
        path=TRIALS/name
        record=json.loads(path.read_text())
        if record.get('status')=='running':raise ValueError('Evaluation still running')
        png=path.with_suffix('.png')
        if png.exists():
            with Image.open(png) as im:
                im.thumbnail((1300,1400))
                im.save(PACKET/f'{i}.png')
        print(i, record['prompt'], 'PNG available' if png.is_file() else 'no image')

def join():
    grades=json.loads((HERE/'masked-grades.json').read_text())
    files=specimens()
    if len(files)!=len(grades) or len(grades)!=8:raise ValueError('Need exactly eight grades')
    rows=[]
    for i,entry in enumerate(files,1):
        name=entry['name']
        path=TRIALS/name
        r=json.loads(path.read_text())
        score=grades[str(i)]
        rated=score['ratings']
        if len(rated)!=3 or any(type(v)!=int or v not in (0,1,2) for v in rated):raise ValueError('Invalid score')
        png=path.with_suffix('.png')
        source=png if png.is_file() else path
        if hashlib.sha256(source.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Masked specimen changed')
        if not png.exists() and any(rated):raise ValueError('Missing drawings score zero')
        status='export failed' if r.get('exportError') else 'partial' if png.exists() and r.get('error') else 'failed' if r.get('error') else 'complete'
        rows.append([BATCH,r['id'],'luna',r['condition'],*rated,r.get('firstRenderedPanelMs'),r.get('totalMs'),status,
                     str(png.relative_to(ENG)) if png.exists() else '',score['reason']])
    with (TRIALS/'reviews.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n');writer.writerow(FIELDS);writer.writerows(rows)
    (HERE/'grading-key.json').write_text(json.dumps(files,indent=2)+'\n')
    print('Joined eight masked engineering grades.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['prepare','join'])
    if parser.parse_args().stage=='prepare':prepare()
    else:join()
