"""Controlled offline variants of the inspected Luna redesign, retaining its worked recursion."""
import json
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from trial import measure
from export_trial import export
from review_studio import register,pin_objective,database

SOURCE=HERE.parent/'structural-revision/lbfgs--luna--inspection.json'
ROOM='lbfgs-direction-detail'
QUESTION=json.loads((ROOT/'evaluation/human/reader-rooms/chain-lbfgs--luna--luna--verified.json').read_bytes())['originalObjective']
def build():
    parent=json.loads(SOURCE.read_bytes())['commands'][0]
    H=np.eye(2);g=np.array([3,18]);x=np.array([3,2])
    A=np.diag([1,9]);assert np.array_equal(A@x,g)
    ds=[(-H@g).tolist()]
    for s in (np.array([-1,-1]),np.array([-1,0])):
        y=A@s;rho=1/(y@s)
        left=np.eye(2)-rho*np.outer(s,y)
        H=left@H@left.T+rho*np.outer(s,s)
        ds.append((-H@g).round(6).tolist())
    assert np.allclose(ds,[[-3,-18],[-3.72,-1.92],[-3,-2.16]])
    base=parent['program'].split('// Explicit result-to-arrow correspondence')[0]
    common="""
function landscape(cx,cy,unit,levels){
  for(const radius of levels){
    const points=[];
    for(let i=0;i<=144;i++){const t=i*2*Math.PI/144;points.push([cx+unit*radius*Math.cos(t),cy-unit*radius*Math.sin(t)/3]);}
    fig.path(points,'#afc4ca','none',1.5);
  }
  fig.circle(cx,cy,3.6,teal);
}
function direction(cx,cy,unit,d,color,length){
  const p=[cx+3*unit,cy-2*unit], n=Math.hypot(...d);
  fig.arrow(p,[p[0]+length*d[0]/n,p[1]-length*d[1]/n],color);fig.circle(p[0],p[1],4,ink);
}
txt(38,542,'How the Stored Pairs Turn the Search Direction',24,ink,'start',700);
txt(38,573,'Same point (3, 2) and gradient (3, 18). Arrows show direction at equal length.',17,muted);
"""
    footer="""
txt(38,864,'Loss contours: ½(x₁² + 9x₂²). The green dot marks the minimum.',17,muted);
txt(38,902,'For n parameters, m stored pairs need 2mn numbers. A dense matrix needs n².',16,muted);
"""
    for i,name in enumerate(('directions','pair-by-pair')):
        if not i:
            art="""
landscape(204,729,22,[2,4,6,8]);direction(204,729,22,ds[0],blue,64);direction(204,729,22,ds[2],orange,64);
txt(450,665,'Gradient alone',20,blue,'start',700);txt(450,696,'(−3, −18) points across the narrow valley.',17,ink);
txt(450,751,'With both stored pairs',20,orange,'start',700);txt(450,782,'(−3, −2.16) turns the step toward the minimum.',17,ink);
"""
        else:
            art="""
const labels=['Gradient Alone','Older Pair','Both Pairs'], tones=[blue,purple,orange];
for(let j=0;j<3;j++){
  const cx=166+327*j;landscape(cx,735,17,[2,4,6,8]);direction(cx,735,17,ds[j],tones[j],55);
  txt(cx,630,labels[j],21,tones[j],'middle',700);
  txt(cx,819,['(−3, −18)','(−3.72, −1.92)','(−3, −2.16)'][j],18,tones[j],'middle',700);
}
"""
        command=dict(parent,height=930,program=base+'\nconst ds='+json.dumps(ds)+';\n'+common+art+footer)
        record=dict(mode='offline',source=SOURCE.name,sourceBatch=SOURCE.parent.name,id='lbfgs',condition=name,
                    originalObjective=QUESTION,prompt=QUESTION,commands=[],directions=ds)
        measure([json.dumps(command)],record)
        path=HERE/(name+'.json');export(record,path.with_suffix('.png'))
        path.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
    with database() as db:
        register(db,ROOM,'How Do Stored Curvature Pairs Turn a Search Step?',HERE/'directions.json',QUESTION)
        register(db,ROOM,'How Do Stored Curvature Pairs Turn a Search Step?',HERE/'pair-by-pair.json',
                 'Show the direction after each stored pair.',parent='initial',ident='pair-by-pair')
        pin_objective(db,ROOM,QUESTION)

if __name__=='__main__':build()
