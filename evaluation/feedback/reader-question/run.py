"""Compare generic and question-aware reviews on the same figures."""
from hashlib import sha256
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
    objective = 'Read this as a standalone explanation. Judge the explanation visible in the image.'
    rubric = instructions()
    for idx, case in enumerate(plan['cases']):
        original = (ROOT / case['path']).read_bytes()
        if sha256(original).hexdigest() != case['sha256']:
            raise ValueError('Source image changed: ' + case['id'])
        pixels = pixels_only(original)
        arms = [('generic', ''), ('focused', case['question'])]
        for arm, focus in (arms if idx % 2 == 0 else reversed(arms)):
            folder = ROOT / 'evaluation/refinement/runs' / (case['id'] + '--reader-question-' + arm)
            folder.mkdir(exist_ok=True)
            saved = folder / 'input.png'
            if saved.exists() and saved.read_bytes() != pixels:
                raise ValueError('Review input changed: ' + case['id'])
            if not saved.exists():
                saved.write_bytes(pixels)

            def inspect(record, _):
                record['review'] = review(objective, pixels, focus, record, rubric=rubric)

            attempt(folder, 'critic', dict(phase='critic', model=MODEL,
                    image=str(saved.relative_to(ROOT)), imageSha256=sha256(pixels).hexdigest(),
                    sourceSha256=case['sha256'], instructions=rubric, prompt=objective, readerQuestion=focus),
                    inspect, False)


if __name__ == '__main__':
    run()
