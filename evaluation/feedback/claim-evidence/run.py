"""Run the frozen claim-to-mark reviewer comparison against anonymous PNGs."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'evaluation/refinement')]

from chains import attempt, pixels_only
from visual_review import MODEL, instructions, review


def run():
    plan = json.loads((HERE / 'plan.json').read_text())
    prompt = 'Read this as a standalone explanation. Judge the explanation visible in the image.'
    baseline = instructions()
    trace = baseline + '\n' + (HERE / 'check.txt').read_text()
    for idx, case in enumerate(plan['cases']):
        source = ROOT / case['path']
        original = source.read_bytes()
        if hashlib.sha256(original).hexdigest() != case['sha256']:
            raise ValueError('Changed source image: ' + case['id'])
        pixels = pixels_only(original)
        arms = [('ordinary', baseline), ('trace', trace)]
        for arm, rubric in arms if idx % 2 == 0 else reversed(arms):
            folder = ROOT / 'evaluation/refinement/runs' / (case['id'] + '--claim-evidence-' + arm)
            folder.mkdir(exist_ok=True)
            saved = folder / 'input.png'
            if saved.exists() and saved.read_bytes() != pixels:
                raise ValueError('Review input changed: ' + case['id'])
            if not saved.exists():
                saved.write_bytes(pixels)

            def inspect(record, _):
                record['review'] = review(prompt, pixels, '', record, rubric=rubric)

            attempt(folder, 'critic', dict(phase='critic', model=MODEL,
                    image=str(saved.relative_to(ROOT)), imageSha256=hashlib.sha256(pixels).hexdigest(),
                    sourceSha256=case['sha256'], instructions=rubric, prompt=prompt), inspect, False)


if __name__ == '__main__':
    run()
