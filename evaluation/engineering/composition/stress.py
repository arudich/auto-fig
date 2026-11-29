"""Exercise the supported composition space using small deterministic figures."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from app import events
from export_trial import export
from study import renderer_digest

ROLES = {'input':['blue','Original Value'], 'result':['teal','New Value']}


def plot(n):
    value = n % 3 + 2
    evidence = [['line',[[.3,.3],[5.6,5.6]],'Calibration','@result'],
                ['guide',[[0,value],[5.8,value]],'Decision Threshold']]
    if n % 4 == 0:
        evidence.append(['gap', ['P', [value,value+1]], 'Reserve', '@result'])
    return dict(kind='frames',title='Locate the Measured Level Before Applying the Update',
                limits=[0,6,0,6],equal=False,x='Time (Hours)',y='Signal (Millivolts)',
                points={'P':[value,value,'@input']}, base=evidence,
                frames=[{'focus':['P']}])


def matrix(n):
    width=4+n%6
    values=[[n%11,[2,'@input',2],*[None]*(width-3)],
            [None,*[[9+j,'@result'] for j in range(width-1)]],
            [0,*[None]*(width-3),[r'$a_1+b_2$','@input',2]]]
    return dict(kind='matrix',title='Keep One Index Across the Three States',sparse=True,
                cols=[str(k) for k in range(width)],rows=['Starting Counts','Updated','Validation'],
                values=values,groups=[[0,1,2,'Shared Pair','@input']],
                links=[[[1,2],[2,width-1],'@result']])


def flow(n):
    others=[f'alternative{i}' for i in range(2+n%3)]
    parts=[['input'],others,['output']]
    nodes=dict(input=['Observe a Value','@input'],output=['Use the Result','@result'])
    nodes.update({name:[f'Take Branch {i+1}', 'neutral'] for i,name in enumerate(others)})
    links=[['input',name,f'Rule {i+1}','@input'] for i,name in enumerate(others)]
    links.extend([[name,'output','','@result'] for name in others])
    return dict(kind='flow',title='Follow the Valid Route',direction=('auto','across','down')[n%3],
                nodes=nodes,stages=parts,links=links)


def steps(n):
    return dict(kind='steps',title='Compare the Two Outcomes on the Same Scale',
                style=('sequence','compare','results')[n%3],
                items=[['Read the Input',r'$b=\frac{3}{5}$','@input'],
                       ['Use the New Value',r'$a=\begin{bmatrix}2\\4\end{bmatrix}$','@result']])


def custom(n):
    anchors=['[38,50]','[w-38,50]','[38,h-51]','[w-38,h-50]']
    position=anchors[n%len(anchors)]
    return dict(kind='vector',title='Label the Signal Near Its Witness',
                height=130+20*(n%3),data={'$ref':'measurements'},program=f'''
                const p={position};
                fig.line([18,h/2],[w-18,h/2],colors.neutral.ink,3);
                fig.circle(...p,8,colors.input.ink);
                fig.callout(p,'Initial Reading '+data[0],colors.input.ink);
                fig.callout([w/2,h/2],'Shared Reference',colors.result.ink);
                ''')


def network(n):
    before=dict(label='Before',links=[['A','B','Request','@input'],['B','A','Reply','@result'],
                                     ['A','C','Old path'],['C','D','Forward']])
    after=dict(label='After',hide=['C'],links=[['A','B','Request','@input'],['B','D','New path','@result']])
    if n % 3 == 0:
        before['groups'] = [[['A','B'],'Primary','@input'], [['C','D'],'Pending','neutral']]
        after['groups'] = [[['A','B'],'Primary','@input']]
    return dict(kind='graph',title='Trace the Same Nodes Across a Link Update',height=330+n%3*15,
                nodes={'A':[0,1,'@input'],'B':[2,1,'@result'],'C':[0,0,'neutral'],'D':[2,0,'neutral']},
                views=[before,after] if n%2 else [before])


def coordinates(n):
    return dict(kind='vector',title='Plot the Same Rule in Data Units',height=210+n%3*10,
                program="""
                const a=fig.axes([10,4,w-20,h-8],{
                    x:[0,3],y:[0,9],xLabel:'Elapsed Time',yLabel:'Distance',
                    xTicks:[0,1,2,3],yTicks:[0,3,6,9]
                });
                a.curve(x=>x*x,0,3,colors.result.ink);
                fig.circle(...a.at(2,4),6,colors.input.ink);
                fig.callout(a.at(2,4),'Observed Value',colors.input.ink);
                """)


def fixtures(extended=False):
    shapes=dict(plot=plot,matrix=matrix,flow=flow,steps=steps,custom=custom)
    if extended:
        shapes.update(network=network,coordinates=coordinates)
    for n,(a,b) in enumerate(product(shapes, repeat=2)):
        for variant in range(6):
            p=n*6+variant
            rows=[['first','second']] if variant%2==0 else [['first'],['second']]
            blocks={'first':shapes[a](p),'second':shapes[b](p+1)}
            if extended and variant==5:
                rows=[['first',['second','outcome']]]
                if n % 2:
                    rows=[{'columns':rows[0],'widths':[1+n%4,1+n%2]}]
                blocks['outcome']=dict(kind='steps',style='results',items=[['Shared Output',p,'@result']])
            yield dict(op='panel', id=f'composition-check-{p:03d}', kind='composition',
                headline='Check Shared Inputs and Their Changing Outcomes', rows=rows,
                numbered=variant>=3, roles=ROLES if variant%3 else {'input':'blue','result':'teal'},
                data={'measurements':[p%11]},blocks=blocks)


def evaluate(spec, folder, browser):
    start=perf_counter()
    source = json.dumps(spec, ensure_ascii=False)
    result=dict(id=spec['id'],kinds=[b['kind'] for b in spec['blocks'].values()],
                sourceSha256=sha256(source.encode()).hexdigest())
    try:
        record=next(events([source]))
        svg=record['svg']
        root=ET.fromstring(svg)
        command=record['command']
        assert len(root.findall('{*}svg'))==len(spec['blocks'])
        boxes=[b for row in command['layoutSummary'] for b in row['blocks']]
        assert all(0<=b['x']<b['x']+b['width']<=1000 for b in boxes)
        assert all(0<=b['y']<b['y']+b['height']<=command['height'] for b in boxes)
        for a,b in combinations(boxes,2):
            assert (a['x']+a['width']<=b['x'] or b['x']+b['width']<=a['x']
                    or a['y']+a['height']<=b['y'] or b['y']+b['height']<=a['y'])
        assert [b['id'] for b in boxes]==list(spec['blocks'])
        result.update(status='complete',sha256=sha256(svg.encode()).hexdigest(),
                      height=command['height'],renderMs=round((perf_counter()-start)*1000,3))
        if browser:
            output=folder/(spec['id']+'--local--layout.png')
            layout={}
            export({'commands':[command]},output,layout=layout)
            result.update(browser=layout, image=output.name)
            record=dict(id=spec['id'],mode='local',model='local',condition='layout',
                        status='complete',commands=[command],sourceSpec=spec,layout=layout)
            output.with_suffix('.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    except (ValueError,RuntimeError,AssertionError) as error:
        result.update(status='failed',error=str(error) or type(error).__name__)
    return result


def run(folder, workers, extended=False):
    folder.mkdir(parents=True,exist_ok=False)
    cases=list(fixtures(extended))
    commands=folder/'commands.json'
    commands.write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n')
    browser_cases={cases[i]['id'] for i in range(2,len(cases),11 if extended else 7)}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes=list(pool.map(lambda case:evaluate(case,folder,case['id'] in browser_cases), cases))
    browser=[r for r in outcomes if 'browser' in r]
    defects=[r['id'] for r in browser for row in r['browser']['panels'] if row['clipped'] or row['overlapCount']]
    summary=dict(controls=len(cases), statuses=Counter(r['status'] for r in outcomes),
                 sourceSha256=sha256(commands.read_bytes()).hexdigest(),rendererSha256=renderer_digest(),
                 browserScenes=len(browser), browserDefects=defects,
                 medianRenderMs=round(median(r['renderMs'] for r in outcomes if 'renderMs' in r),3),
                 results=outcomes)
    (folder/'checks.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'},ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--extended',action='store_true')
    arguments=parser.parse_args()
    run(arguments.folder,arguments.workers,arguments.extended)
