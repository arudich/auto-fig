"""Compare two models' review instructions against the same archived pixels."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT / 'evaluation/refinement'), str(ROOT)]

from chains import attempt, pixels_only
import chains
from pilot import MODELS, deadline
from visual_review import instructions, review


def inspect(job):
    case, model, arm, rubric = job
    original = (ROOT / case['image']).read_bytes()
    if hashlib.sha256(original).hexdigest() != case['sha256']:
        raise ValueError('Changed fixed-image specimen ' + case['id'])
    png = pixels_only(original)
    folder = chains.HERE / 'runs' / f"{case['id']}--transfer-review-{model}-{arm}"
    folder.mkdir(exist_ok=True)
    focus = case['focus'] if arm == 'focused' else ''

    def perform(record, _):
        with deadline(65):
            record['review'] = review(case['topic'], png, focus, record, rubric=rubric, model=MODELS[model])

    _, result = attempt(folder, 'critic', dict(phase='critic', image=case['image'], imageSha256=case['sha256'],
                        sentPngSha256=hashlib.sha256(png).hexdigest(), model=MODELS[model],
                        instructions=rubric, readerQuestion=focus), perform, False)
    return result.get('error', '')


def main():
    rubric_file = HERE / 'critic-contract.txt'
    if not rubric_file.exists():
        rubric_file.write_text(instructions())
    rubric = rubric_file.read_text()
    plan = json.loads((HERE / 'critic-plan.json').read_bytes())
    block = [('luna','ordinary'), ('sol','focused'), ('sol','ordinary'), ('luna','focused')]
    jobs = [(case,model,arm,rubric) for i,case in enumerate(plan['cases'])
            for model,arm in (block if i % 2 == 0 else block[::-1])]
    with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context('spawn')) as pool:
        for offset in range(0,len(jobs),2):
            errors = list(pool.map(inspect,jobs[offset:offset+2]))
            if any('chatgpt plan usage limit' in error.lower() or 'http error 429' in error.lower() for error in errors):
                break


if __name__ == '__main__':
    main()
