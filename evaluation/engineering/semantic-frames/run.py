"""Run frozen, paired Sol comparisons with the normal panel stream and renderer."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ENG=HERE.parent
ROOT=ENG.parents[1]
sys.path[:0]=[str(ROOT),str(ENG)]
from evaluation.learning.coverage import assigned_stage, coverage
from harness import ROUTE_KINDS, for_turn, frames_instructions, input_context, MATCHED_VIEW_REQUEST, MATCHED_VIEW_GUIDE
from pilot import run
from title_review import RULE


def read(path):
    return json.loads(path.read_bytes())


def signatures(catalog):
    return dict(line.split(': ',1) for line in catalog.splitlines() if ': ' in line)


def compact(case):
    lookup=signatures((ROOT/'drawing-api.md').read_text())
    names=['frames',*case.get('alternatives',[])]
    return (HERE/'brief.txt').read_text()+'\n'+'\n'.join(f'{name}: {lookup[name]}' for name in names)+'\n'


def short_vector():
    short=(HERE/'brief.txt').read_text()
    start=short.index('Use frames whenever')
    end=short.index('\n\nvector:',start)
    return (short[:start]+'Draw in vector. For a comparison, define shared data, a common transform, '
            'and the small amount of state that changes. Choose custom geometry where it improves the evidence. '
            'Only add a second panel if the first would omit an essential part of the answer.'+short[end:])


def baseline(row, ref):
    catalog=subprocess.check_output(['git','show',ref+':drawing-api.md'],cwd=ROOT,text=True)
    editorial=subprocess.check_output(['git','show',ref+':drawing.md'],cwd=ROOT,text=True)
    index,schema=catalog.split('\n\n',1)
    route=json.loads(input_context([],[],row['prompt'])).get('drawing_contract')
    if route in ROUTE_KINDS:
        tags=(*ROUTE_KINDS[route],'vector')
        lines=[line for line in catalog.splitlines() if line.partition(':')[0] in tags]
        return editorial+'\n'+RULE+'\nAvailable operations for this turn\n'+'\n'.join(lines)
    hint='\n\n'+MATCHED_VIEW_GUIDE if MATCHED_VIEW_REQUEST.search(row['prompt']) else ''
    return index+'\n\n'+editorial+'\n'+RULE+'\nDrawing API\n'+schema+hint


def freeze(stage):
    plan=read(HERE/(stage+'.json'))
    folder=HERE/stage
    folder.mkdir(exist_ok=True)
    bank={row['id']:row for row in read(ENG/'prompts.json')}
    archive={row['id']:row for row in coverage()['rows']}
    rows=[]
    for case in plan['cases']:
        row=bank.get(case['id'],case)
        previous=archive.get(row['id'],{})
        if assigned_stage(row)!=plan.get('bankStage',stage) or previous.get('challengeOnly'):
            raise ValueError('Study case is outside its allowed bank stage.')
        if plan.get('fresh',stage!='development') and (previous.get('exact') or previous.get('related')):
            raise ValueError('The validation case already has a recorded run.')
        contracts={}
        for arm in plan.get('arms',['compact']):
            if arm=='compact':
                text=frames_instructions() if plan.get('compactReference')=='preview' or stage=='fresh-transfer' else compact(case)
            elif arm=='short-vector':
                text=short_vector()
            elif arm=='frames-preview':
                text=for_turn(input_context([],[],row['prompt']))
            else:
                text=baseline(row,plan['baseline'])
            digest=hashlib.sha256(text.encode()).hexdigest()
            contract=folder/'contracts'/(digest+'.txt')
            contract.parent.mkdir(exist_ok=True)
            contract.write_text(text)
            contracts[arm]=digest
        rows.append(dict(row=row,contracts=contracts))
    with (folder/'frozen.json').open('x') as file:
        json.dump(rows,file,ensure_ascii=False,indent=2)
        file.write('\n')


def live(stage, ident):
    folder=HERE/stage
    plan=read(HERE/(stage+'.json'))
    case=next(case for case in plan['cases'] if case['id']==ident)
    cell=next(cell for cell in read(folder/'frozen.json') if cell['row']['id']==ident)
    for arm in case.get('order',plan.get('arms',['compact'])):
        digest=cell['contracts'][arm]
        contract=(folder/'contracts'/(digest+'.txt')).read_text()
        if hashlib.sha256(contract.encode()).hexdigest()!=digest:
            raise ValueError('The frozen contract changed.')
        run(cell['row'],'sol',arm,folder,85,contract_override=contract,capture_first=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['development','validation','validation-2','ablation','integration','fresh-transfer','state-tracks','final-fresh','shared-tracks-transfer'])
    parser.add_argument('target')
    args=parser.parse_args()
    if args.target=='freeze':
        freeze(args.stage)
    else:
        live(args.stage,args.target)
