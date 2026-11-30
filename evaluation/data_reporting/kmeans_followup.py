"""Recode the reviewed figures and probe the fixed-view label failure locally."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from export_trial import export

HERE = Path(__file__).resolve().parent
STUDY = HERE/'kmeans-followup'
ROOM = 'chain-kmeans-3d-trajectory--sol--sol--data-review'

KEY = """fig.text(18,18,`${data.points.length} Fixed 3D Points · One Camera and Scale`,17,colors.black.ink,'start');
const centers=['blue','teal','orange'].map((name,i)=>['diamond','Center '+i,colors[name].ink]);
fig.legend([12,36,w-24,35],[...centers,['dot','Point Assignment',colors.neutral.ink],
   ['arrow','Move Since Previous View',colors.neutral.ink]],{size:15});"""

VIEWS = """const {points,states}=data,{index,from}=view;
const p=fig.space3d([10,5,w-20,h-54],[[-4.5,-3,-3.6],[4.1,5.8,3.9]]),palette=['blue','teal','orange'];
for(const x of [-4,-2,0,2,4])p.line([x,-3,-3.6],[x,5.8,-3.6],'#e0e6ec',1);
for(const y of [-3,-1,1,3,5.8])p.line([-4.5,y,-3.6],[4.1,y,-3.6],'#e0e6ec',1);
p.scatter(points,{groups:states[index].labels,palette});
states[index].centers.forEach((end,i)=>{
 const color=colors[palette[i]].ink,start=states[from].centers[i];
 p.motion(start,end,{color,radius:8});
 p.symbol(end,'diamond',color,8);
});
p.triad([7,h-94,66]);
fig.textBox([12,h-26,w-24,24],view.caption,{size:14,align:'center'});"""

CHART = """const {states}=data, color=colors.blue.ink, last=states.length-1;
const points=states.map((s,i)=>[i,s.inertia]);
const f=fig.axes([18,10,w*.69-18,224],{x:[-.34,last+.36],y:[0,1640],title:'Measured Inertia',
 xLabel:'Iteration',yLabel:'Squared arbitrary units',xTicks:points.map(([i])=>i),yTicks:[0,500,1000,1500]});
f.path(points,color,'none',3);
points.forEach(([i,v])=>{
 const p=f.at(i,v),snapshot=[0,2,last].includes(i);
 fig.symbol(p,snapshot?'ring':'dot',color,snapshot?6:4);
 if(snapshot)fig.symbol(p,'dot',color,2.6);
 fig.text(p[0]+(i===1?10:0),p[1]-13,+v.toFixed(2),14,color);
});
const x=w*.72, width=w-x-18;
fig.textBox([x,30,width,35],`${(100*(1-states[last].inertia/states[0].inertia)).toFixed(1)}% Lower Inertia`,{size:22,color,weight:700});
fig.textBox([x,75,width,53],'Inertia adds the squared distances from points to their assigned centers.',{size:15});
fig.textBox([x,135,width,65],`At the final update, inertia falls with ${states[last].changed} assignment changes.`,{size:15});"""


def run(destination):
    destination.mkdir(parents=True,exist_ok=True)
    room=json.loads((HERE.parent/'human/reader-rooms'/(ROOM+'.json')).read_text())
    source=room['revisions'][0]['scene'][0]
    preferred=deepcopy(source)
    for key,program in [('key',KEY),('snapshots',VIEWS),('objective',CHART)]:
        preferred['blocks'][key]['program']=program
    fixture=dict(op='panel',kind='vector',id='main',height=240,headline='Fixed View Axis Key',
                 fitLabels=False,views=[{'label':'Before'},{'label':'After'}],
                 program="fig.arrow([8,55],[2,55]); fig.text(1,55,'x',13); fig.text(w/2,120,'Unchanged',18);")
    records=[
        ('initial', source, room['revisions'][0]['sha']),
        ('critic-edit',room['revisions'][1]['scene'][0],room['revisions'][1]['sha']),
        ('compact',preferred,None),
        ('fixed-view-probe',fixture,None),
    ]
    results={}
    for name,panel,source_hash in records:
        record=dict(topic='kmeans-3d-trajectory',model='local',mode='local',condition=name,
                    commands=[panel],layout={},sourceImageSha256=source_hash)
        export(record,destination/(name+'.png'),layout=record['layout'],stroke_audit=True)
        record['status']='complete'
        record['programBytes']=sum(len(b.get('program','').encode()) for b in panel.get('blocks',{'main':panel}).values())
        (destination/(name+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
        results[name]=dict(bytes=record['programBytes'],layout=record['layout'])
    (destination/'audit.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=STUDY/'library')
    args=parser.parse_args()
    for name,row in run(args.out).items():
        print(name,row['bytes'],[(p['clipped'],p['overlaps']) for p in row['layout']['panels']])
