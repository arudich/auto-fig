"""Freeze and evaluate matched Sol figure-composition trials."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(HERE.parent)]

from harness import composition_instructions, for_turn, frames_instructions, input_context
from pilot import run
from export_trial import export
from trial import measure


def read(path):
    return json.loads(path.read_bytes())


def renderer_digest():
    paths=[*ROOT.glob('*.py'),ROOT/'vector_tools.js',
           ROOT/'web/plates.js',ROOT/'web/label-check.js']
    entries={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()
             for path in sorted(paths)}
    return hashlib.sha256(json.dumps(entries,sort_keys=True).encode()).hexdigest()


def verify_renderer(frozen):
    expected=frozen.get('rendererSha256')
    if expected and renderer_digest()!=expected:
        raise ValueError('The renderer differs from the frozen study. Use a new study for this runtime.')
    return expected


def reference(arm, case=None):
    if arm['reference']=='archived compact':
        def previous(file):
            return subprocess.check_output(['git','show',arm['revision']+':'+file],cwd=ROOT,text=True)
        cap=next(line for line in previous('drawing-api.md').splitlines() if line.startswith('frames:'))
        return previous('drawing-frames.md').rstrip()+'\n\n'+cap+'\n'
    current=frames_instructions()
    if arm['reference']=='current':
        return current
    if arm['reference']=='concise':
        return (HERE/'concise-reference.txt').read_text()
    if arm['reference']=='compact-v2':
        return (HERE/'compact-reference-v2.txt').read_text()
    if arm['reference']=='active compact':
        return composition_instructions()
    if arm['reference']=='active without graph':
        return ''.join(line for line in composition_instructions().splitlines(keepends=True)
                       if not line.startswith('- graph for '))
    if arm['reference'] == 'active without gap':
        guide = composition_instructions()
        gap = ' gap:[A,B] labels the distance between positions with the same x or y and draws a bracket tied to both.'
        if guide.count(gap) != 1:
            raise ValueError('The gap ablation must remove exactly one documented operation.')
        return guide.replace(gap, '')
    if arm['reference'] == 'active without vector gap':
        guide = composition_instructions()
        example = next((line for line in guide.splitlines() if line.startswith('For a measured gap in a custom plot,')), '')
        if not example or guide.count(example) != 1:
            raise ValueError('The ablation must remove only the vector gap example.')
        return guide.replace('\n\n' + example, '')
    if arm['reference']=='default':
        return for_turn(input_context([],[],case['prompt']))
    if arm['reference']=='current without layout cue':
        start=current.index('Before drawing,')
        end=current.index('Show what stays fixed',start)
        return current[:start]+current[end:]
    raise ValueError('Unknown reference.')


def planned_calls(plan):
    arms = [arm['id'] for arm in plan['arms']]
    cases = plan['cases']
    identifiers = [case['id'] for case in cases]
    if len(set(arms)) != len(arms) or len(set(identifiers)) != len(identifiers):
        raise ValueError('Use distinct case and arm identifiers.')
    if any(sorted(case['order']) != sorted(arms) for case in cases):
        raise ValueError('Run each arm exactly once within each case.')
    calls = len(cases) * len(arms)
    cap = plan['budget']['solCalls']
    if type(cap) is not int or not 0 < calls <= cap:
        raise ValueError(f'The comparison needs {calls} Sol calls. Its limit is {cap!r}.')
    return calls


def freeze(name):
    plan=read(HERE/(name+'.json'))
    calls = planned_calls(plan)
    folder=HERE/name
    (folder/'contracts').mkdir(parents=True,exist_ok=True)
    arms={}
    for case in plan['cases']:
        contracts={}
        for arm in plan['arms']:
            text=reference(arm,case)
            digest=hashlib.sha256(text.encode()).hexdigest()
            (folder/'contracts'/(digest+'.txt')).write_text(text)
            contracts[arm['id']]=digest
        arms[case['id']]=contracts
    with (folder/'frozen.json').open('x') as file:
        json.dump(dict(plan=plan,contracts=arms,plannedCalls=calls,rendererSha256=renderer_digest()),
                  file,ensure_ascii=False,indent=2)
        file.write('\n')


def live(name, workers):
    folder=HERE/name
    frozen=read(folder/'frozen.json')
    planned_calls(frozen['plan'])
    verify_renderer(frozen)
    for digest in all_digests(frozen):
        text=(folder/'contracts'/(digest+'.txt')).read_text()
        if hashlib.sha256(text.encode()).hexdigest()!=digest:
            raise ValueError('The frozen reference changed.')
    # Each child is a process so its signal deadline and scientific renderer
    # remain independent. Keep the arm order within a case.
    cases=[case['id'] for case in frozen['plan']['cases']]
    with ThreadPoolExecutor(max_workers=workers) as dispatcher:
        codes=list(dispatcher.map(lambda key: subprocess.call(
            [sys.executable,__file__,name,'case',key]),cases))
    return max(codes,default=0)


def run_case(name,key):
    folder=HERE/name
    frozen=read(folder/'frozen.json')
    planned_calls(frozen['plan'])
    case=next(c for c in frozen['plan']['cases'] if c['id']==key)
    for arm in case['order']:
        renderer=verify_renderer(frozen)
        digest=case_contracts(frozen,key)[arm]
        text=(folder/'contracts'/(digest+'.txt')).read_text()
        if hashlib.sha256(text.encode()).hexdigest()!=digest:
            raise ValueError('The frozen reference changed.')
        run(case,'sol',arm,folder,90,contract_override=text,capture_first=True,renderer_digest=renderer)
        verify_renderer(frozen)


def case_contracts(frozen, key):
    contracts = frozen['contracts']
    return contracts[key] if key in contracts else contracts


def all_digests(frozen):
    return {digest for case in frozen['plan']['cases']
            for digest in case_contracts(frozen,case['id']).values()}


def replay(name,dest):
    source=HERE/name
    target=HERE/dest
    target.mkdir(exist_ok=True)
    renderer=renderer_digest()
    for file in sorted(source.glob('*--sol--*.json')):
        original=read(file)
        raw=original.get('rawOutput','')
        artifact=target/file.name
        if artifact.exists():
            raise FileExistsError(artifact)
        record=dict(id=original['id'],mode='offline',model='gpt-6.2-sol',condition=original['condition'],
                    sourceBatch='composition/'+name,source=file.name,originalStatus=original['status'],
                    rawSha256=hashlib.sha256(raw.encode()).hexdigest(),rendererSha256=renderer,
                    commands=[],layout={})
        if raw:
            try:
                measure([raw],record)
                export(record,artifact.with_suffix('.png'),layout=record['layout'],stroke_audit=True)
                record['status']='complete'
            except (ValueError,RuntimeError) as error:
                record.update(status='failed',error=str(error))
        else:
            record.update(status='unavailable',error='No model response bytes were recorded.')
        artifact.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
        print(artifact.name,record['status'],record.get('error',''))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study')
    parser.add_argument('mode',choices=('freeze','live','case','replay'))
    parser.add_argument('case',nargs='?')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.mode=='freeze':
        freeze(args.study)
    elif args.mode=='case':
        run_case(args.study,args.case)
    elif args.mode=='replay':
        replay(args.study,args.case)
    else:
        raise SystemExit(live(args.study,args.workers))
