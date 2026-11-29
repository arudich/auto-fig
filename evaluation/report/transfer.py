"""Build a harness handoff from matched runs and identified visual observations."""
import hashlib
import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_text())


def transfer_evidence(folder):
    plan = read(folder / 'plan.json')
    if 'comparisons' in plan:
        measured = run_path(str(folder / 'assess.py'))['compare']()
        if measured != read(folder / 'assessment.json'):
            raise ValueError('Cross-model assessment differs from the frozen results.')
        return {k:v for k,v in measured.items() if k not in ('outcomes','validationOutcomes','criticDetails')}
    findings = read(folder / 'assessment.json')
    families = {case['family'] for case in plan['cases']}
    if len(families) < 2:
        raise ValueError('A transfer handoff needs observations from two unrelated prompt families.')
    arms = plan['arms']
    if len(arms) != 2 or len(set(arms)) != 2 or plan['fixedImageArm'] not in arms:
        raise ValueError('Specify two distinct comparison arms and the fixed image source.')
    drawer = plan['drawer']
    trials = []
    for case in plan['cases']:
        key = case['id']
        item = dict(family=case['family'], checks=case['checks'], drawings={}, critics={})
        for arm in arms:
            path = folder / f'{key}--{drawer["name"]}--{arm}.json'
            record = read(path)
            if record['prompt'] != case['prompt'] or record['model'] != drawer['model'] or record['condition'] != arm:
                raise ValueError(f'Unmatched drawing for {key}, {arm}')
            contract = (folder / 'contracts' / (record['instructionsSha256'] + '.txt')).read_bytes()
            if hashlib.sha256(contract).hexdigest() != record['instructionsSha256']:
                raise ValueError(f'Drawing instruction snapshot changed for {key}, {arm}')
            preview = path.with_suffix('.png').is_file()
            complete = bool(preview and record.get('totalMs') is not None
                            and not (record.get('error') or record.get('exportError')))
            item['drawings'][arm] = dict(complete=complete, hasImage=preview,
                                         firstPanelMs=record.get('firstRenderedPanelMs'),
                                         assessment=findings['cases'][key]['drawing'][arm])
            review_path = ROOT / findings['cases'][key]['critics'][arm]
            review = read(review_path)
            original = folder / f'{key}--{drawer["name"]}--{plan["fixedImageArm"]}.png'
            if (review['prompt'] != case['prompt'] or ROOT / review['image'] != original
                    or review['imageSha256'] != hashlib.sha256(original.read_bytes()).hexdigest()):
                raise ValueError(f'Critic inputs changed for {key}, {arm}')
            item['critics'][arm] = dict(image=review['imageSha256'], status=review['status'],
                                        observation=review.get('review', {}).get('observation'))
        item['criticFinding'] = findings['cases'][key]['criticFinding']
        trials.append(item)
    return dict(study=str(folder.relative_to(ROOT)), trials=trials, design=plan['design'],
                projectChanges=findings['projectChanges'], decision=findings['decision'],
                limitations=findings['limitations'], nextExperiment=findings['nextExperiment'])
