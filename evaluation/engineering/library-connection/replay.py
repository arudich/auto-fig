"""Render archived comparison scenes with the native vector view layout."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ENG = HERE.parent
ROOT = ENG.parents[1]
sys.path.insert(0,str(ROOT))
from export_trial import export
from figures import render
from trial import measure


def load(name):
    path = ENG/name
    record = json.loads(path.read_bytes())
    panel, = record['commands']
    return path,panel


def save(name, source, panel, original, *, parity=False):
    dest = HERE/f'{name}--local--native-views.json'
    record = dict(id=name,mode='offline',source=source.name,sourceBatch=source.parent.name,commands=[],
                  replayAuthor='editor',replayLabel='Native view layout from saved drawing',
                  layout={},svgParity=parity,
                  wireBytesBefore=wire_bytes(original),wireBytesAfter=wire_bytes(panel))
    measure([json.dumps(panel)],record)
    export(record,dest.with_suffix('.png'),layout=record['layout'])
    assert not any(p['clipped'] or p['overlapCount'] for p in record['layout']['panels']), record['layout']
    dest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(name, record['wireBytesBefore'], record['wireBytesAfter'], record['svgParity'],flush=True)


def wire_bytes(panel):
    return len(json.dumps(panel,ensure_ascii=False,separators=(',',':')).encode())


def build_graph():
    source, live = load('sol-linked-views/toposort--sol--linked-views.json')
    _, reference = load('sol-linked-views/toposort--local--linked-render.json')
    start,layout = reference['program'].split('fig.compare(',1)
    declaration,body = layout.split('],({cycle},w,h)=>{',1)
    assert declaration == "[32,10,936,472],[{label:'Without a Dependency Cycle'},{label:'With a Dependency Cycle',cycle:true}"
    assert body.endswith('});')
    panel = dict(reference, views=[{'label':'Without a Dependency Cycle'},
                                  {'label':'With a Dependency Cycle','cycle':True}],
                 viewBounds=[32,10,936,472], program=start+'const {cycle}=view;'+body[:-3])
    assert render(panel)==render(reference)
    save('toposort',source,panel,live,parity=True)


def margin():
    source, live = load('sol-api-reference/svm-margin--sol--focused.json')
    palette,rest = live['program'].split('const A=',1)
    _,rest = rest.split('const dash=',1)
    marks,body = rest.split('views.forEach((v,i)=>{',1)
    body,_ = body.split(' }); fig.line([34,326]',1)
    start = 'const l=15+i*330, x=l+19, y=255, s=29;'
    assert body.startswith(start)
    body = 'const v=view,{A,neg,pos}=data,x=(w-261)/2,y=221,s=29;'+body[len(start):]
    body = body.replace('fig.text(l+154,25,v.title,20,ink);','')
    body = body.replace('i===1?0:13','v.moveD?0:13')
    body = body.replace('l+150,281','w/2,253').replace('l+150,306','w/2,278')
    before_b = [6,3]
    before_d = [8,4.8]
    panel = dict(live,height=337,views=[
        dict(label='1. Starting Classifier', b=before_b,d=before_d,
             result='A and B Are Support Vectors',measure='$|AB|=4$ units'),
        dict(label='2. Move the Distant Point D', b=before_b,d=[7,5.8],move=[before_d,[7,5.8]],moveD=True,
             result='Same Boundary, Same Margin',measure='$|AB|=4$ units'),
        dict(label='3. Move the Margin Point B', b=[5,4],d=before_d,move=[before_b,[5,4]],old=True,
             result='Boundary Tilts, Margin Narrows',measure=r'$|AB|=\sqrt{10}\approx3.16$ units'),
    ], data=dict(A=[2,3],neg=[[1,1.3],[1,4.9]],pos=[[7,1.2]]),
        key='Squares = negative · circles = positive · dashed = margin edges · dotted = old boundary. The margin is widest when both A and B touch its edges.',
        program=palette+'const dash='+marks+body)
    save('svm-margin',source,panel,live)


if __name__ == '__main__':
    build_graph()
    margin()
