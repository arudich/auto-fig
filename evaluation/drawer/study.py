"""Run the frozen single-round drawer memory experiment. Resume without rebilling."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ENG = HERE.parent / 'engineering'
sys.path.insert(0, str(ENG))
from pilot import deadline, run, stream_http

ARMS = ('cold', 'harness', 'roots', 'full')
DEVELOP = 'union-find'
DRAWINGS = ENG / 'drawer-memory'
OPT = HERE / 'optimizer'
MODEL = 'gpt-6.2-sol'

def read(path):
    return json.loads(path.read_text())

def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(path)

def memory(arm):
    past = read(HERE / 'source-memory.json')
    if arm == 'full': return past
    if arm == 'roots': return [p['problem'] for p in past]
    return []

def parent(arm):
    return 'seed' if arm=='cold' else 'source'

def draw(task, label, contract):
    DRAWINGS.mkdir(exist_ok=True)
    path = DRAWINGS / f'{task["id"]}--luna--{label}.json'
    run(task, 'luna', label, DRAWINGS, 90, contract_override=contract)
    record = read(path)
    if record.get('status')=='running':
        raise RuntimeError(f'Unfinished drawing already reserved at {path}')
    if record['instructionsSha256'] != hashlib.sha256(contract.encode()).hexdigest() or record['prompt'] != task['prompt']:
        raise ValueError(f'Frozen inputs differ for {path}')
    return path

def trace(path):
    record = read(path)
    return {k:record.get(k) for k in ('prompt','commands','error','exportError','firstRenderedPanelMs','totalMs')}

def ask(arm, phase, instructions, data, paths):
    path = OPT / f'{arm}--{phase}.json'
    pics = [p.with_suffix('.png') for p in paths if p.with_suffix('.png').is_file()]
    record = dict(arm=arm, phase=phase, model=MODEL, instructions=instructions, input=data,
                  images=[dict(path=str(p.relative_to(HERE.parents[1])),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in pics])
    if path.exists():
        stored = read(path)
        if any(record[k]!=stored[k] for k in record):raise ValueError('Optimizer inputs changed')
        if stored['status']=='running':raise RuntimeError(f'Unfinished optimizer call already reserved at {path}')
        return stored.get('answer',{})
    with path.open('x') as claim:
        json.dump(dict(record,status='running'),claim)
    chunks = []
    start = time.perf_counter()
    try:
        images = [p.read_bytes() for p in pics]
        with deadline(90):
            for chunk in stream_http('direct', json.dumps(data), lambda u:record.update(usage=u), model=MODEL,
                                     instructions_override=instructions, preview_png=images[0] if images else None,
                                     comparison_png=images[1] if len(images)>1 else None, output_limit=1600):
                chunks.append(chunk)
        answer = json.loads(''.join(chunks))
        if not isinstance(answer,dict): raise ValueError('Expected an object')
        record.update(answer=answer,status='complete')
    except Exception as exc:
        record.update(status='failed',error=str(exc))
    finally:
        record.update(raw=''.join(chunks),elapsedMs=round(1000*(time.perf_counter()-start)))
        save(path,record)
    return record.get('answer',{})

PROPOSE = """You maintain a fast technical diagram drawer. Inspect its current contract and a development rollout. Use the attached PNG when available. Identify a visible explanatory or runtime failure and propose one short instruction that could transfer across subjects. The allowed change is appending one general paragraph, with no topic-specific answers, names, numbers or schemas. Consult the supplied improvement memory, considering the model and task behind each observation. Cite the matching problem verbatim or name a new one. You may supersede a prior direction. Return a JSON object with string fields problem, diagnosis, edit, prediction, risk. Keep edit under 600 characters. State what visible development outcome would count as a fix."""
SELECT = """Select an instruction contract for future diagrams. Both options were run once on the same development prompt. Inspect both traces and all supplied images in the stated order. Use the assigned improvement memory to assess the rationale and its transfer risks. Value visual evidence, correctness, readability, stream completion and latency. Keep the parent on a tie or if the change lacks visible benefit. Return a JSON object with choice (parent or candidate), outcome (what actually improved or regressed), and reason. Ground the outcome in the example. Treat timings as single observations."""
def develop(task,arm):
    base = (HERE / (parent(arm)+'.txt')).read_text()
    original = draw(task,parent(arm),base)
    context = dict(contract=base,development=trace(original),memory=memory(arm))
    proposal = ask(arm,'proposal',PROPOSE,context,[original])
    edit = proposal.get('edit')
    valid = all(isinstance(proposal.get(k),str) and proposal[k].strip() for k in ('edit','problem','prediction','risk','diagnosis'))
    allowed = valid and len(edit)<=600 and not re.search(r'\b(union|compression|representative|union.find|disjoint.set)\b',edit,re.I)
    decision = dict(arm=arm,selected='parent',reason='Proposal failed the pre-execution screen.')
    if allowed:
        candidate = base+'\n\n'+edit.strip()+'\n'
        new = draw(task,arm,candidate)
        states = [trace(original),trace(new)]
        labels = [name for name,p in zip(('parent','candidate'),(original,new)) if p.with_suffix('.png').exists()]
        selection = ask(arm,'selector',SELECT,dict(contract=base,proposal=proposal,memory=memory(arm),
                        parent=states[0],candidate=states[1],imageOrder=labels),[original,new])
        keep = (selection.get('choice')=='candidate' and new.with_suffix('.png').exists()
                and all(isinstance(selection.get(k),str) and selection[k].strip() for k in ('reason','outcome')))
        decision.update(selected='candidate' if keep else 'parent',reason=selection.get('reason','Incomplete selector response'),
                        outcome=selection.get('outcome'),prediction=proposal['prediction'])
        if keep:base=candidate
        if keep and arm=='full':
            past=memory(arm)
            entry=next((r for r in past if r['problem']==proposal['problem']),None)
            if entry is None:
                entry=dict(problem=proposal['problem'],attempts=[]);past.append(entry)
            entry['attempts'].append(dict(context='Luna · union–find development · target round 1',diagnosis=proposal['diagnosis'],
                                         edit=edit,prediction=proposal['prediction'],outcome=selection['outcome']))
            save(HERE/'continued-memory.json',past)
    (OPT/(arm+'.txt')).write_text(base)
    decision['sha256']=hashlib.sha256(base.encode()).hexdigest()
    save(OPT/(arm+'--decision.json'),decision)

def main(stage):
    tasks = {x['id']:x for x in read(HERE/'tasks.json')}
    OPT.mkdir(exist_ok=True)
    if stage=='develop':
        for arm in ARMS: develop(tasks[DEVELOP],arm)
    else:
        contracts={arm:(OPT/(arm+'.txt')).read_text() for arm in ARMS}
        for arm,contract in contracts.items():
            if hashlib.sha256(contract.encode()).hexdigest()!=read(OPT/(arm+'--decision.json'))['sha256']:
                raise ValueError('Selected contract changed')
        for topic,arms in [('consistent-hash',ARMS),('cross-validation',ARMS[::-1])]:
            for arm in arms:draw(tasks[topic],arm,contracts[arm])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['develop','evaluate'])
    main(parser.parse_args().stage)
