"""Run one frozen Sol comparison per topic, with exact prompts and images."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
ENG = HERE.parent
ROOT = ENG.parents[1]
sys.path[:0] = [str(ROOT), str(ENG)]
from pilot import deadline, run
import visual_review


def review(case, arm, *, structured=False):
    run_dir = ROOT/'evaluation/refinement/runs'/(case['id']+'--sol-design')
    suffix = '-schema' if structured else ''
    path = run_dir/f'visual-review-{arm}{suffix}.json'
    image = (ROOT/case['image']).read_bytes()
    brief = (HERE/f'review-{arm}.txt').read_text()
    record = dict(phase='critic', model=visual_review.DEFAULT_MODEL, image=case['image'],
                  imageSha256=hashlib.sha256(image).hexdigest(), instructions=brief)
    run_dir.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('x') as file:
            json.dump(dict(record, status='running'), file)
    except FileExistsError:
        return
    start = monotonic()
    try:
        with deadline(90):
            record['review'] = visual_review.review(case['question'], image, '', record,
                                                  rubric=brief, model=record['model'], structured=structured)
        record['status'] = 'complete'
    except Exception as exc:
        record.update(status='failed', error=str(exc))
    record['elapsedMs'] = round((monotonic()-start)*1000)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
    print(case['id'], arm, record['status'], record.get('error',''), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('id')
    parser.add_argument('--schema-smoke', action='store_true',
                        help='Check the current structured-output transport on the frozen FFT image.')
    args = parser.parse_args()
    plan = json.loads((HERE/'plan.json').read_text())
    if args.schema_smoke:
        if args.id != 'fft':
            parser.error('The schema smoke test uses the FFT case.')
        case = next(c for c in plan['reviewCases'] if c['id'] == args.id)
        review(case, 'baseline', structured=True)
        sys.exit()
    for index, case in enumerate(plan['drawerCases']):
        if case['id'] == args.id:
            bank = json.loads((ENG/'prompts.json').read_text())
            row = next(p for p in bank if p['id'] == args.id)
            arms = plan['drawerArms'][::1 if index == 0 else -1]
            for arm in arms:
                run(row, 'sol', arm, HERE, 90, contract_override=(HERE/f'draw-{arm}.txt').read_text(),
                    capture_first=True)
            break
    else:
        for index, case in enumerate(plan['reviewCases']):
            if case['id'] == args.id:
                for arm in ('baseline','candidate')[::1 if index == 0 else -1]:
                    review(case, arm)
                break
        else:
            parser.error('Choose a topic in the study plan.')
