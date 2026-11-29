"""One-round matched workflows with exact review inputs and measured phase times."""
from concurrent.futures import ProcessPoolExecutor
import argparse
from contextlib import closing
from fcntl import flock, LOCK_EX, LOCK_NB
from hashlib import sha256
import multiprocessing
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(HERE.parent))

from chains import (BANK, ENG, MODELS, attempt, deadline, digest, draw_seed, export, for_turn,
                    input_context, measure, pixels_only, read, save, scene_after, stream_http)
from visual_review import instructions, review

SELF_TASK = 'Inspect this draft against the original question. Fix the largest concrete problem in what the reader can see or infer. Preserve correct evidence. If the figure already works, send noop.'
EDIT_RULE = 'Verify the requested change against the actual image and original question. Fix the relevant marks, maintain correct evidence, and remove superseded panels. Finish after the repair.'


def work(job):
    case, drawer, critic, rubric, study, fresh = job
    topic = case['id']
    source = ROOT/case['seed'][drawer]
    folder = HERE.parent/'runs'/f'{topic}--{study}-{drawer}-{critic}'
    folder.mkdir(exist_ok=True)
    closed = folder/'workflow.json'
    if closed.exists():
        return read(closed)
    if not source.exists() and (topic,drawer) in fresh:
        source.parent.mkdir(exist_ok=True)
        draw_seed(BANK[topic],drawer,'current',source.parent,100,capture_first=True)
    seed = read(source)
    image = source.with_suffix('.png')
    assert seed['status'] != 'running'
    assert seed['prompt'] == BANK[topic]['prompt']
    assert seed['model'] == MODELS[drawer]
    manifest = dict(topic=topic,drawer=drawer,critic=critic,seed=str(source.relative_to(ROOT)),
                    question=seed['prompt'], reviews=[], edits=[])
    if not image.is_file():
        manifest['status'] = 'missing seed'
        manifest['error'] = seed.get('error') or seed.get('exportError')
        save(closed,manifest)
        return manifest
    pixels = pixels_only(image.read_bytes())
    original_hash = digest(image)
    manifest['seedSha256'] = original_hash
    scene = scene_after([],seed['commands'])
    instruction = SELF_TASK
    critique_path = None
    if critic != 'self':
        def critique(record,_):
            with deadline(70):
                record['review'] = review(seed['prompt'],pixels,'',record,rubric=rubric,model=MODELS[critic])
        path,c = attempt(folder,'quality-critic',dict(phase='critic',model=MODELS[critic],
                         image=str(image.relative_to(ROOT)),imageSha256=original_hash,
                         sentPngSha256=sha256(pixels).hexdigest(),instructions=rubric),critique,False)
        assert c['imageSha256']==original_hash and c['instructions']==rubric
        critique_path = str(path.relative_to(ROOT))
        manifest['reviews'].append(critique_path)
        if c['status'] != 'complete' or c['review']['decision']=='finish':
            manifest['status'] = 'reviewer stopped' if c['status']=='complete' else 'review failed'
            manifest['error'] = c.get('error')
            save(closed,manifest)
            return manifest
        r=c['review']
        instruction='\n'.join((r['observation'],r['instruction'],'Preserve: '+r['preserve']))

    context = input_context([],scene,instruction,seed['prompt'])
    contract = for_turn(context)+'\n'+EDIT_RULE

    def revise(record,path):
        parts=[]
        timeout = 100 if drawer=='sol' else 70
        started=time.monotonic()
        try:
            with deadline(timeout), closing(stream_http('direct',context,lambda u:record.update(usage=u),
                      model=MODELS[drawer],preview_png=pixels,instructions_override=contract)) as response:
                def chunks():
                    for delta in response:
                        parts.append(delta)
                        yield delta
                measure(chunks(),record,scene=scene)
        except Exception as exc:
            record['streamError'] = str(exc)
            raise
        finally:
            record['requestMs']=round(1000*(time.monotonic()-started))
            record['raw']=''.join(parts)
            after=scene_after(scene,record['commands'])
            if after and after!=scene:
                try:
                    export(dict(commands=after),path.with_suffix('.png'),layout=record.setdefault('layout',{}))
                    record['outputSha256']=digest(path.with_suffix('.png'))
                except Exception as exc:
                    record['exportError']=str(exc)
                    if not record.get('streamError'):
                        raise

    path,d = attempt(folder,'quality-draw',dict(phase='drawer',model=MODELS[drawer],id=topic,
                        originalObjective=seed['prompt'],prompt=instruction,context=context,instructions=contract,
                        parentSha256=original_hash,criticism=critique_path,commands=[]),revise,False)
    assert d['parentSha256']==original_hash and d['criticism']==critique_path
    manifest['edits'].append(str(path.relative_to(ROOT)))
    manifest['status'] = d['status'] if path.with_suffix('.png').is_file() else (
        'unchanged draft' if d['status']=='complete' else 'draw failed')
    manifest['error'] = d.get('error')
    save(closed,manifest)
    return manifest


def main(study):
    plan=read(study/'plan.json')
    fresh = {tuple(pair) for pair in plan.get('freshSeeds',[['rank-one','sol']])}
    seeds = {(case['id'],drawer) for case in plan['cases'] for drawer,_ in plan['paths']}
    if not fresh <= seeds:
        raise ValueError('A fresh seed must belong to a declared workflow.')
    maximum = len(fresh) + len(plan['cases']) * sum(1 + (critic != 'self') for _,critic in plan['paths'])
    if maximum > plan['maxProviderCalls']:
        raise ValueError(f'The workflow matrix can use {maximum} calls, above the declared ceiling.')
    stamp = study/'critic-contract.txt'
    if not stamp.exists():
        stamp.write_text(instructions())
    jobs = [(case,drawer,critic,stamp.read_text(),study.name,fresh)
            for case in plan['cases'] for drawer,critic in plan['paths']]
    finished = study/'batch.json'
    if finished.exists() and all(
        (HERE.parent/'runs'/f"{case['id']}--{study.name}-{drawer}-{critic}"/'workflow.json').is_file()
        for case,drawer,critic,*_ in jobs
    ):
        return
    start=time.monotonic()
    with ProcessPoolExecutor(4,mp_context=multiprocessing.get_context('spawn')) as pool:
        for offset in range(0,len(jobs),4):
            results=list(pool.map(work,jobs[offset:offset+4]))
            if any('chatgpt plan usage limit' in (r.get('error') or '').lower() or
                   'http error 429' in (r.get('error') or '').lower() for r in results):
                break
    save(finished,dict(wallSeconds=round(time.monotonic()-start,2),planned=len(jobs)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study',type=Path,default=HERE)
    study = parser.parse_args().study.resolve()
    if study.parent != HERE.parent:
        parser.error('Choose a study folder inside evaluation/refinement.')
    with (study/'plan.json').open() as lock:
        flock(lock, LOCK_EX | LOCK_NB)
        main(study)
