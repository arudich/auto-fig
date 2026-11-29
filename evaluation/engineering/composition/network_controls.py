"""Hold network evidence fixed while comparing authored commands for matched diagrams."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from export_trial import export
from trial import measure


MANUAL = """
const ink=colors.black.ink;
const palette=t=>colors[t.startsWith('@')?t.slice(1):t];
const hidden=new Set(view.hide||[]), ys=Object.values(data.nodes).map(n=>n[1]);
const ymin=Math.min(...ys), ymax=Math.max(...ys);
const at=key=>{const [x,y]=data.nodes[key];return [w/2+x*(w-100)/4,48+(ymax-y)*(h-96)/(ymax-ymin)];};
const near=(a,b,dist)=>{const s=Math.hypot(b[0]-a[0],b[1]-a[1]);return [
 a[0]+dist*(b[0]-a[0])/s,a[1]+dist*(b[1]-a[1])/s];};
for(const [a,b,label,tone] of view.links){
 if(hidden.has(a)||hidden.has(b))continue;
 const u=at(a),v=at(b),c=palette(tone).ink;
 const start=near(u,v,25), finish=near(v,u,25);
 if(data.directed)fig.arrow(start,finish,c);else fig.line(start,finish,c,2.6);
 if(label)fig.callout([(u[0]+v[0])/2,(u[1]+v[1])/2],label,c);
}
for(const [key,[, ,tone]] of Object.entries(data.nodes)){
 if(hidden.has(key))continue;
 const [x,y]=at(key),color=palette(tone);
 fig.rect({x:x-22,y:y-18,width:44,height:36,rx:6,fill:color.fill,stroke:color.ink,'stroke-width':1.6});
 fig.text(x,y,key,19,color.ink);
}
"""


def fill():
    return dict(id='network-fill-control',headline='Eliminating One Node Connects Its Neighbors',directed=False,
        nodes={'A':[0,2,'@removed'],'B':[-1,1,'@remaining'],'C':[1,1,'@remaining'],'D':[-1,0,'neutral']},
        roles={'removed':['orange','Eliminated'],'remaining':['blue','Retained'],'new':['teal','New Coupling']},
        views=[{'label':'Before Eliminating A','links':[
            ['A','B','−1','@removed'],['A','C','−1','@removed'],['B','D','−1','neutral']]},
               {'label':'After Eliminating A','hide':['A'],'links':[
            ['B','C','−¼','@new'],['B','D','−1','neutral']]}],
        outcome=dict(kind='steps',style='results',items=[
            ['New B–C Coupling','−¼','@new','Both B and C shared neighbor A.'],
            ['Existing B–D Coupling','−1','neutral','D did not connect to A.']]))


def residual():
    return dict(id='network-residual-control',headline='A Reverse Residual Edge Redirects the Earlier Assignment',
        directed=True,nodes={'S':[-2,1,'neutral'],'A':[0,2,'neutral'],'B':[0,0,'neutral'],'T':[2,1,'neutral']},
        roles={'used':['blue','Original Unit'],'reversed':['orange','Cancel the Middle Edge'],
               'updated':['teal','After Reassignment']},
        views=[{'label':'Augment in the Residual Graph','links':[
            ['S','B','Send 1','@updated'],['B','A','Undo 1','@reversed'],['A','T','Send 1','@updated']]},
               {'label':'Updated Flow in the Original Graph','links':[
            ['S','A','1','@used'],['A','T','1','@used'],['S','B','1','@updated'],['B','T','1','@updated']]}],
        outcome=dict(kind='steps',style='results',items=[
            ['Flow on A→B','0','@reversed','Undoing the old middle step frees both routes.'],
            ['Flow Reaching T','2','@updated','One through A and one through B.']]))


def generate(folder):
    folder.mkdir(parents=True,exist_ok=False)
    for fixture in (fill(),residual()):
        for arm in ('manual','graph'):
            if arm=='manual':
                network=dict(kind='vector',height=355,views=fixture['views'],
                             data={'nodes':fixture['nodes'],'directed':fixture['directed']},program=MANUAL)
            else:
                network=dict(kind='graph',height=355,nodes=fixture['nodes'],views=fixture['views'],
                             directed=fixture['directed'])
            spec=dict(op='panel',id='main',kind='composition',headline=fixture['headline'],
                      roles=fixture['roles'],rows=['network','outcomes'],
                      blocks={'network':network,'outcomes':fixture['outcome']})
            raw=json.dumps(spec,ensure_ascii=False,separators=(',',':'))
            record=dict(id=fixture['id'],model='local',mode='local',condition=arm,
                        sourceBytes=len(raw.encode()),commands=[],layout={})
            output=folder/f'{fixture["id"]}--local--{arm}.json'
            try:
                measure([raw],record)
                export(record,output.with_suffix('.png'),layout=record['layout'])
                record['status']='complete'
            except (ValueError,RuntimeError) as error:
                record.update(status='failed',error=str(error))
            output.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
            print(output.name,record['sourceBytes'],record.get('error',record['status']))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    generate(parser.parse_args().folder)
