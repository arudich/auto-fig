"""Freeze and run a paired Sol API-reference comparison on the validation bank."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ENG = HERE.parent
ROOT = ENG.parents[1]
sys.path[:0] = [str(ROOT), str(ENG)]
from evaluation.learning.coverage import assigned_stage, coverage
from harness import for_turn, input_context
from pilot import run
from title_review import RULE


def read(path):
    return json.loads(path.read_bytes())


def freeze():
    plan = read(HERE/'plan.json')
    fresh = {r['id'] for r in coverage()['rows'] if not (r['exact'] or r['related'] or r['challengeOnly'])}
    bank = {r['id']:r for r in read(ENG/'prompts.json')}
    catalog = dict(line.split(': ',1) for line in (ROOT/'drawing-api.md').read_text().splitlines()
                   if ': ' in line)
    brief = (ROOT/'drawing.md').read_text()+'\n'+RULE+'\n'
    reference = (HERE/'reference.txt').read_text()
    rows = []
    for case in plan['cases']:
        ident = case['id']
        row = bank[ident]
        if assigned_stage(row) != plan['split'] or ident not in fresh:
            raise ValueError(f'{ident} is not fresh in the chosen evaluation split.')
        context = input_context([], [], row['prompt'])
        baseline = for_turn(context)
        optional = '\n'.join(name+': '+catalog[name] for name in case['alternatives'])
        candidate = brief+reference+'\nOptional computed alternatives\n'+optional+'\n'
        contracts = {}
        for arm, text in [('full',baseline),('focused',candidate)]:
            path = HERE/'contracts'/(hashlib.sha256(text.encode()).hexdigest()+'.txt')
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)
            contracts[arm] = path.stem
        rows.append(dict(row=row, contracts=contracts))
    with (HERE/'frozen.json').open('x') as file:
        json.dump(rows,file,ensure_ascii=False,indent=2)
        file.write('\n')


def live(ident):
    study = read(HERE/'plan.json')
    case = next(case for case in study['cases'] if case['id'] == ident)
    cell = next(row for row in read(HERE/'frozen.json') if row['row']['id'] == ident)
    for arm in case['order']:
        digest = cell['contracts'][arm]
        contract = (HERE/'contracts'/(digest+'.txt')).read_text()
        if hashlib.sha256(contract.encode()).hexdigest() != digest:
            raise ValueError('The frozen contract changed.')
        run(cell['row'], 'sol', arm, HERE, 95, contract_override=contract, capture_first=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['freeze', *(c['id'] for c in read(HERE/'plan.json')['cases'])])
    arg = parser.parse_args().target
    if arg == 'freeze':
        freeze()
    else:
        live(arg)
