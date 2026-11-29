"""Compare the same two spatial explanations with an explicit and a shared projection."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from export_trial import export
from trial import measure


MANUAL_PROJECTION = """
function makeProjection([left,top,w,h],[lo,hi]){
 const a=35*Math.PI/180,e=26*Math.PI/180;
 const p=([x,y,z])=>[y*Math.cos(a)-x*Math.sin(a),
   (x*Math.cos(a)+y*Math.sin(a))*Math.sin(e)-z*Math.cos(e)];
 const bounds=[lo[0],hi[0]].flatMap(x=>[lo[1],hi[1]].flatMap(y=>[lo[2],hi[2]].map(z=>p([x,y,z]))));
 const xs=bounds.map(v=>v[0]),ys=bounds.map(v=>v[1]);
 const aX=Math.min(...xs),bX=Math.max(...xs),aY=Math.min(...ys),bY=Math.max(...ys);
 const s=Math.min(w/(bX-aX),h/(bY-aY));
 function at(v){const [x,y]=p(v);return [left+w/2+s*(x-(aX+bX)/2),top+h/2+s*(y-(aY+bY)/2)];}
 return {at,line:(a,b,c,s)=>fig.line(at(a),at(b),c,s),arrow:(a,b,c)=>fig.arrow(at(a),at(b),c),
  path:(v,c,f,w)=>fig.path(v.map(at),c,f,w),label:(v,t,c)=>fig.callout(at(v),t,c)};
}
"""


def flux():
    # Side length two, unit +Z normal, constant flux density with Z component 3.
    program="""
const p=PROJECTION([34,42,w-68,h-78],[[-1,-1,0],[2,2,3]]) ;
const wind=colors.field.ink,normal=colors.flux.ink,plane=colors.neutral.ink;
p.path([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],plane,'#e6ecee',2);
p.arrow([0,0,0],[2,1,3],wind);
p.arrow([0,0,0],[2,1,0],colors.neutral.ink);
p.arrow([2,1,0],[2,1,3],normal);
p.arrow([-.76,-.76,0],[-.76,-.76,1.35],plane);
p.label([-.76,-.76,1.35],'Surface Normal',plane);
p.label([1.5,.75,2.25],'Field (2, 1, 3)',wind);
p.label([2,1,1.7],'Normal Component 3',normal);
p.label([1,1,0],'Area 4',plane);
"""
    return ('surface-flux-decomposition','Only the Normal Component Contributes to Flux',
            {'field':['blue','Field'],'flux':['teal','Across the Surface']},
            {'direction':dict(kind='vector',title='Resolve the Field at the Surface',
                              height=356,program=program),
             'outcomes':dict(kind='steps',style='results',
                             items=[['Along the Surface','0','neutral'],
                                    ['Across the Surface','3 × 4 = 12','@flux']])})


def volume():
    # Both tetrahedra share the same triangle. Their signed heights differ.
    program="""
const p=PROJECTION([38,30,w-76,h-60],[[-1.2,-1, -1.25],[1.4,1.25,1.25]]);
const o=[0,0,0],a=[1.2,0,0],b=[0,1.2,0],top=[.15,.15,1],bottom=[.15,.15,-1];
const back=colors.negative.ink,front=colors.positive.ink,base=colors.neutral.ink;
p.path([a,b,bottom],back,colors.negative.fill,2);
p.line(o,bottom,back,2);
p.path([o,a,b],base,'#f0f4f3',2);
p.path([a,b,top],front,colors.positive.fill,2);
p.line(o,top,front,2);
p.label(top,'Above the Oriented Base',front);
p.label(bottom,'Below the Oriented Base',back);
p.label([.68,.43,0],'Base Area 0.72',base);
"""
    return ('signed-tetrahedral-volume','Signed Volume Changes Across an Oriented Base',
            {'positive':['teal','Positive'],'negative':['purple','Negative']},
            {'direction':dict(kind='vector',title='Keep the Same Triangle and Change Height',
                              height=402,program=program),
             'outcomes':dict(kind='steps',style='results',
                             items=[['Signed Height +1','+0.24','@positive'],
                                    ['Signed Height −1','−0.24','@negative']])})


def generate(folder):
    folder.mkdir(parents=True,exist_ok=False)
    for fixture in (flux,volume):
        ident,headline,roles,blocks=fixture()
        for arm in ('manual','space3d'):
            art=blocks['direction']
            program=art['program'].replace('PROJECTION','makeProjection' if arm=='manual' else 'fig.space3d')
            if arm=='manual':
                program=MANUAL_PROJECTION+program
            spec=dict(op='panel',id='main',kind='composition',headline=headline,rows=['direction','outcomes'],
                      roles=roles,blocks=dict(blocks,direction=dict(art,program=program)))
            source=json.dumps(spec,ensure_ascii=False,separators=(',',':'))
            record=dict(id=ident,condition=arm,model='local',mode='local',sourceBytes=len(source.encode()),
                        commands=[],layout={})
            asset=folder/f'{ident}--local--{arm}.json'
            try:
                measure([source],record)
                export(record,asset.with_suffix('.png'),layout=record['layout'])
                record['status']='complete'
            except (ValueError,RuntimeError) as error:
                record.update(status='failed',error=str(error))
            asset.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
            print(asset.name,record['sourceBytes'],record['status'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    generate(parser.parse_args().folder)
