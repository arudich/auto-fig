"""Test small and structural edits against the exact persistent composition scene."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(HERE.parent)]
from export_trial import export
from harness import for_turn, input_context
from pilot import deadline
from providers import stream_http
from trial import measure


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def inputs():
    own=dict(op='panel',id='main',kind='composition',
        headline='A Measured Delay Uses Part of the Budget',rows=[['reading','outcomes']],
        roles={'measurement':['blue','Observed Delay'],'budget':['teal','Delay Budget']},
        data={'reading':4,'budget':6},blocks={
            'reading':dict(kind='frames',title='Locate the Reading',equal=False,y='Delay (ms)',limits=[0,4,0,8],
                points={'Observed':[2,{'$ref':'reading'},'@measurement']},
                base=[['guide',[[0,{'$ref':'budget'}],[4,{'$ref':'budget'}]],'Budget','@budget']],
                frames=[{'focus':['Observed']}]),
            'outcomes':dict(kind='matrix',title='Read the Same Two Values',cols=['Delay (ms)'],
                rows=['Observed','Limit'],values=[[[{'$ref':'reading'},'@measurement']],[[{'$ref':'budget'},'@budget']]])
        })
    upstream=read(HERE/'production-recheck/sequential-vs-snapshot-update--sol--native.json')['commands'][0]
    yield dict(id='shared-read-edit',scene=own,
               objective='Show where the measured delay lies against a fixed 6 ms budget.',
               change='Change the measured delay from 4 ms to 5.5 ms in the plot and table. Make its highlight purple everywhere. Leave the 6 ms budget and all labels and layout as they are.')
    yield dict(id='insert-aligned-outcomes',scene=upstream,source='composition/production-recheck',
               objective='Compare which stored value Jacobi and Gauss–Seidel read from the same start.',
               change='Keep both of the flow diagrams. Immediately before them, add a small visual comparison of the starting point (0, 0) and the two outcomes (2, 2) and (2, 4/3) on one set of x and y axes. Use consistent labels, and keep the equations and all data unchanged.')


def freeze(folder):
    folder.mkdir(exist_ok=False)
    metadata=[]
    for case in inputs():
        source=dict(id=case['id'],mode='local',model='local',condition='seed',commands=[],layout={})
        measure([json.dumps(case['scene'],ensure_ascii=False)],source)
        seed=source['commands'][0]
        source_file=folder/f"{case['id']}--local--seed.json"
        export(source,source_file.with_suffix('.png'),layout=source['layout'])
        source['status']='complete'
        write(source_file,source)
        context=input_context([], [seed], case['change'], objective=case['objective'])
        contract=for_turn(context)
        digest=sha256(contract.encode()).hexdigest()
        (folder/(digest+'.txt')).write_text(contract)
        metadata.append(dict(id=case['id'],parent=source_file.name,context=json.loads(context),
                             instructionsSha256=digest,expectedChange=case['change'],
                             origin=case.get('source','local controlled specimen')))
    write(folder/'frozen.json',metadata)


def check(key, start, result):
    same_id=start['id']==result['id'] and start['headline']==result['headline']
    if key=='shared-read-edit':
        role=result['roles']['measurement']
        return dict(sameFigure=same_id,sameBlocks=start['blocks']==result['blocks'],sameRows=start['rows']==result['rows'],
                    measurement=result['data']['reading']==5.5,budget=result['data']['budget']==6,
                    purple=(role[0] if isinstance(role,list) else role)=='purple')
    new=set(result['blocks'])-set(start['blocks'])
    maps=[name for name in new if result['blocks'][name]['kind'] in ('frames','vector')]
    row_ids=[name for row in result['rows'] for name in ([row] if isinstance(row,str) else row)]
    return dict(sameFigure=same_id,keptBothFlows=all(result['blocks'].get(name)==start['blocks'][name]
                                                 for name in ('jacobi','seidel')),
                addedComparison=bool(maps),beforeFlows=bool(maps) and row_ids.index(maps[0])<row_ids.index('jacobi'))


def run(folder, case):
    ident=case['id']
    target=folder/f'{ident}--sol--edit.json'
    reference=(folder/(case['instructionsSha256']+'.txt')).read_text()
    if sha256(reference.encode()).hexdigest()!=case['instructionsSha256']:
        raise ValueError('The edit contract differs from the frozen copy.')
    context=case['context']
    scene=context['scene']
    record=dict(id=ident,condition='edit',model='gpt-6.2-sol',status='running',
                prompt=case['expectedChange'],context=context,commands=[],layout={},
                instructionsSha256=case['instructionsSha256'],parent=case['parent'])
    with target.open('x') as file:
        json.dump(record,file)
    raw=[]
    start=perf_counter()
    try:
        with deadline(100), closing(stream_http('direct',json.dumps(context,ensure_ascii=False),
                lambda usage:record.update(usage=usage),model=record['model'],instructions_override=reference)) as response:
            def capture():
                for chunk in response:
                    raw.append(chunk)
                    yield chunk
            measure(capture(),record,scene=scene)
        revised=record['commands'][-1]
        record['checks']=check(ident,scene[0],revised)
        export(record,target.with_suffix('.png'),layout=record['layout'])
        record['status']='complete'
    except Exception as error:
        record.update(status='failed',error=str(error))
    finally:
        record.update(rawOutput=''.join(raw),elapsedMs=round((perf_counter()-start)*1000))
        write(target,record)
    print(ident,record['status'],record.get('checks',record.get('error')))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('action',choices=('freeze','live'))
    args=parser.parse_args()
    if args.action=='freeze':
        freeze(args.folder)
    else:
        for case in read(args.folder/'frozen.json'):
            run(args.folder,case)
