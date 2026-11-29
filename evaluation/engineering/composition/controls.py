"""Render equivalent local layouts and record their authored source sizes."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from export_trial import export
from trial import measure


def projection():
    roles = {'input':['blue','Measured'], 'fit':['teal','Fitted'], 'error':['orange','Residual']}
    graph = dict(kind='frames', title='Project onto the Model', equal=True, limits=[-.3,3.5,-.3,3.5],
                 points={'Origin':[0,0], 'Fit':[2,2,'@fit'], 'Measured':[1,3,'@input']},
                 base=[['line',[[0,0],[3.3,3.3]],'Model span','neutral'],
                       ['arrow',['Origin','Measured'],'','@input'],['arrow',['Origin','Fit'],'','@fit'],
                       ['arrow',['Fit','Measured'],'Residual','@error'],
                       ['path',[[1.84,1.84],[1.68,2],[1.84,2.16]]]],
                 frames=[{'unlabeled':['Origin']}])
    table = dict(kind='matrix', title='Read the Three Vectors', cols=['First','Second'],
                 rows=['Measured','Fitted','Residual'],
                 values=[[[1,'@input'],[3,'@input']],[[2,'@fit'],[2,'@fit']],[[-1,'@error'],[1,'@error']]])
    proof = dict(kind='steps', title='Check the Right Angle',
                 items=[['Model Direction','$a=(1,1)$'],['Residual','$r=(-1,1)$','@error'],
                        ['Dot Product',r'$a^\top r=0$']])
    native = dict(kind='composition',rows=[['graph','table'],'proof'],roles=roles,numbered=True,
                  blocks={'graph':graph,'table':table,'proof':proof})
    custom = dict(kind='vector',height=515,program=r"""
const ink='#243347',b='#355f97',g='#146c5a',o='#99511b',n='#5e7476';
const t=(x,y,s,f=19,c=ink,a='start')=>fig.text(x,y,s,f,c,a);
t(28,59,'1  Project onto the Model',23);t(523,59,'2  Read the Three Vectors',23);
for(const [i,[name,c]] of [['Measured',b],['Fitted',g],['Residual',o]].entries()){
 fig.line([28+155*i,21],[51+155*i,21],c,3);t(57+155*i,21,name,17,c);
}
const q=fig.frame([77,91,280,280],[-.3,3.5],[-.3,3.5]);
q.line([0,0],[3.3,3.3],n,2);q.arrow([0,0],[1,3],b);q.arrow([0,0],[2,2],g);q.arrow([2,2],[1,3],o);
q.path([[1.84,1.84],[1.68,2],[1.84,2.16]],n,'none',2);
t(178,97,'Measured',19,b);t(279,194,'Fit',19,g);t(145,183,'Residual',19,o);t(102,306,'Model span',17,n);
t(729,114,'First',17,n,'middle'); t(876,114,'Second',17,n,'middle');
for(const [i,[name,color,fill,coords]] of [['Measured',b,'#d9e8fa',[1,3]],['Fitted',g,'#c4e8dd',[2,2]],['Residual',o,'#ffe2c4',[-1,1]]].entries()){
 const y=157+i*61;t(523,y,name,19,color);
 coords.forEach((v,j)=>{const x=664+j*147;fig.rect({x,y:y-23,width:130,height:46,fill,rx:4});t(x+65,y,String(v),18,color,'middle');});
}
t(28,394,'3  Check the Right Angle',23);
for(const [i,[title,content,fill]] of [['Model Direction','a = (1, 1)','#f0f4f3'],['Residual','r = (−1, 1)','#ffe2c4'],['Dot Product','a · r = 0','#f0f4f3']].entries()){
 const x=28+i*320;fig.rect({x,y:422,width:292,height:72,fill,rx:6});t(x+14,445,title,19);t(x+14,475,content,18);
 if(i<2)fig.arrow([x+299,457],[x+315,457],n);
}
""")
    return 'projection-story','The Residual Is Perpendicular to the Model Span',native,custom


def sweep():
    roles={'rising':['blue','Segment A'],'falling':['orange','Segment B'],'stable':['teal','Segment C']}
    chart=dict(kind='frames',title='Watch the Neighbors Meet',x='Sweep Position',y='Height',
               limits=[0,4,0,4],equal=False,points={'Crossing':[2,2,'neutral']},
               base=[['line',[[.1,1],[3.9,3]],'A','@rising'],['line',[[.1,3],[3.9,1]],'B','@falling'],
                     ['line',[[.1,3.6],[3.9,3.6]],'C','@stable'],['guide',[[2,0],[2,3.93]],'Sweep']],
               frames=[{'focus':['Crossing'],'unlabeled':['Crossing']}])
    table=dict(kind='matrix',title='Read the Active Order',cols=['Before','After'],
               rows=['Highest','Middle','Lowest'],values=[
                   [['C','@stable'],['C','@stable']],[['B','@falling'],['A','@rising']],
                   [['A','@rising'],['B','@falling']]])
    steps=dict(kind='steps',title='Update the Neighbor Pair',items=[
        ['At the Crossing','A and B have the same height'],['After the Crossing','Their order swaps']])
    native=dict(kind='composition',rows=['chart',['table','steps']],roles=roles,
                blocks={'chart':chart,'table':table,'steps':steps})
    custom=dict(kind='vector',height=657,program=r"""
const ink='#243347',n='#5e7476',color={A:'#355f97',B:'#99511b',C:'#146c5a'},fill={A:'#d9e8fa',B:'#ffe2c4',C:'#c4e8dd'};
const t=(x,y,s,f=19,c=ink,a='start')=>fig.text(x,y,s,f,c,a);
for(const [i,key] of ['A','B','C'].entries()){
 const x=29+i*165;fig.rect({x,y:13,width:17,height:17,fill:fill[key],rx:4});t(x+24,22,'Segment '+key,17,color[key]);
}
t(28,63,'Watch the Neighbors Meet',23);
const q=fig.frame([82,102,816,236],[0,4],[0,4]);
for(let i=0;i<5;i++){q.line([i,0],[i,4],'#dce5ec',1);q.line([0,i],[4,i],'#dce5ec',1);
 t(q.at(i,0)[0],356,String(i),16,n,'middle');t(62,q.at(0,i)[1],String(i),16,n,'end');}
t(36,81,'Height',17,n);t(490,385,'Sweep Position',17,n,'middle');
for(const [[p,r],key] of [[[[.1,1],[3.9,3]],'A'],[[[.1,3],[3.9,1]],'B'],[[[.1,3.6],[3.9,3.6]],'C']]){
 q.line(p,r,color[key],3.5);t(921,q.at(...r)[1],key,19,color[key]);}
q.line([2,0],[2,4],n,2);fig.circle(...q.at(2,2),7,n);t(q.at(2,0)[0]+12,110,'Sweep',17,n);
t(28,432,'Read the Active Order',23);t(526,432,'Update the Neighbor Pair',23);
t(216,472,'Before',17,n,'middle');t(369,472,'After',17,n,'middle');
for(const [i,[label,states]] of [['Highest',['C','C']],['Middle',['B','A']],['Lowest',['A','B']]].entries()){
 const y=511+47*i;t(28,y,label,19);
 states.forEach((key,j)=>{const x=153+153*j;fig.rect({x,y:y-19,width:125,height:38,fill:fill[key],rx:4});t(x+62,y,key,19,color[key],'middle');});
}
for(const [i,[label,v]] of [['At the Crossing','A and B have the same height'],['After the Crossing','Their order swaps']].entries()){
 const y=466+81*i;fig.rect({x:526,y,width:440,height:68,fill:'#f0f4f3',rx:5});t(541,y+22,label,20);t(541,y+48,v,18);}
""")
    return 'sweep-story','Crossing Segments Swap Their Active Order',native,custom


def record_control(folder, ident, headline, arm, spec):
    target=folder/f'{ident}--local--{arm}.json'
    if target.exists():
        raise FileExistsError(target)
    command=dict(spec,op='panel',id='main',headline=headline)
    raw=json.dumps(command,ensure_ascii=False,separators=(',',':'))
    record=dict(id=ident,model='local',mode='local',condition=arm,
                sourceBytes=len(raw.encode()),commands=[],layout={})
    try:
        measure(iter([raw]),record)
        export(record,target.with_suffix('.png'),layout=record['layout'])
        record['status']='complete'
    except (ValueError,RuntimeError) as error:
        record.update(status='failed',error=str(error))
    target.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(target.name,record['sourceBytes'],record.get('error','ok'))


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for case in (projection,sweep):
        ident,headline,native,custom=case()
        for arm,spec in (('composition',native),('vector',custom)):
            record_control(folder,ident,headline,arm,spec)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    generate(parser.parse_args().destination)
