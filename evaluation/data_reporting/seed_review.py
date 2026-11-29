"""Seed a review room with a data-bound draw, a visual critique, and one edit."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from evaluation.refinement.chains import attempt, read, save, scene_after
from export_trial import export
from harness import for_turn
from providers import DEFAULT_MODEL, stream_http
from trial import measure
from visual_review import instructions, review

from . import cases, drawer_context, load_case

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / 'evaluation/refinement/runs'


def seed(case_id, *, retry=False):
    case, dataset, digest = load_case(case_id)
    objective = case['prompt']
    folder = RUNS / f'{case_id}--sol--sol--data-review'
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / 'chain.json'
    first = folder / f'{case_id}-{DEFAULT_MODEL}-text.json'
    if not first.exists():
        subprocess.run([sys.executable, str(ROOT/'evaluate_drawer.py'), '--data-case', case_id,
                        '--out', str(folder)], cwd=ROOT, check=True)
    draft = read(first)
    if (draft['datasetSha256'] != digest or draft['passage'] != objective
            or draft.get('error') or draft.get('exportError')):
        raise ValueError('The initial figure needs a complete drawing on the pinned input.')

    def stage(ident, draw):
        image = draw.with_suffix('.png')
        return dict(id=ident, run=str(draw.relative_to(ROOT)), image=str(image.relative_to(ROOT)),
                    sha=sha256(image.read_bytes()).hexdigest())

    stages = [stage('initial', first)]
    png = first.with_suffix('.png').read_bytes()
    scene = scene_after([], draft['commands'])
    rubric = instructions()

    def critique(record, _path):
        record['review'] = review(objective, png, '', record, rubric=rubric,
                                  model=DEFAULT_MODEL, structured=True)

    p, critic = attempt(folder, 'critic-1', dict(phase='critic', model=DEFAULT_MODEL,
                        prompt=objective, image=stages[0]['image'], imageSha256=stages[0]['sha']),
                        critique, retry)
    if critic['imageSha256'] != stages[0]['sha']:
        raise ValueError('The critique used a different initial PNG.')
    stages[0]['criticism'] = str(p.relative_to(ROOT))
    result = dict(topic=case_id, title=case['title'], room='chain-'+folder.name,
                  drawer='sol', critic='sol', protocol='data-review', originalObjective=objective,
                  dataCase=case_id, datasetSha256=digest, stages=stages)
    if critic['status'] != 'complete' or critic['review']['decision'] == 'finish':
        result['stop'] = ('Critic '+critic['status'] if critic['status'] != 'complete'
                          else 'Critic requested no further edit')
        save(manifest, result)
        return result

    proposal = critic['review']
    feedback = '\n'.join((proposal['observation'], proposal['instruction'], 'Preserve '+proposal['preserve']))
    context = drawer_context(case, dataset, [], scene, feedback, objective)
    contract = for_turn(context)

    def revise(record, path):
        chunks = []
        with closing(stream_http('direct', context, lambda usage:record.update(usage=usage),
                                  model=DEFAULT_MODEL, preview_png=png,
                                  instructions_override=contract, time_limit=110)) as stream:
            def recorded():
                for delta in stream:
                    chunks.append(delta)
                    yield delta
            try:
                measure(recorded(), record, scene=scene, dataset=dataset)
            finally:
                record['raw'] = ''.join(chunks)
        record['sceneAfter'] = scene_after(scene, record['commands'])
        if not record['sceneAfter'] or record['sceneAfter'] == scene:
            raise ValueError('The drawer returned no changed figure.')
        record['layout'] = {}
        export(dict(commands=record['sceneAfter']), path.with_suffix('.png'),
               layout=record['layout'], stroke_audit=True)

    p, revision = attempt(folder, 'draw-1', dict(phase='drawer', model=DEFAULT_MODEL, id=case_id,
                          condition='revision 1', originalObjective=objective, prompt=feedback,
                          context=json.loads(context), instructions=contract,
                          datasetSha256=digest, parentSha256=stages[0]['sha'],
                          criticism=stages[0]['criticism'], commands=[]), revise, retry)
    if revision['parentSha256'] != stages[0]['sha'] or revision['criticism'] != stages[0]['criticism']:
        raise ValueError('The revision used a different critique or parent figure.')
    if revision['status'] == 'complete':
        stages.append(stage('edit-1', p))
    result['stop'] = 'One critic-guided revision' if len(stages)>1 else 'Drawer '+revision['status']
    save(manifest, result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=cases())
    parser.add_argument('--retry', action='store_true', help='Retry a failed critic or revision once.')
    args = parser.parse_args()
    print(seed(args.case, retry=args.retry)['room'])
