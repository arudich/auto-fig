"""Run Sol on the real saved pixels with the original question and no review hints."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

from providers import DEFAULT_MODEL
from visual_review import instructions, review

HERE = Path(__file__).resolve().parent
ROOMS = HERE.parent / 'human' / 'reader-rooms'
STUDY = HERE / 'refinement'


def run(arm, workers, study=STUDY):
    plans = json.loads((study / 'review_cases.json').read_bytes())
    folder = study / arm
    folder.mkdir(exist_ok=True)
    contract = instructions()
    (folder/'instructions.txt').write_text(contract)

    def one(plan):
        path = folder / (plan['id']+'.json')
        if path.exists():
            raise FileExistsError(path)
        room = json.loads((ROOMS/(plan['room']+'.json')).read_bytes())
        revision = room['revisions'][plan['revision']]
        image_path = ROOMS / 'images' / (revision['sha']+'.png')
        png = image_path.read_bytes()
        assert sha256(png).hexdigest() == revision['sha']
        record = dict(id=plan['id'], model=DEFAULT_MODEL, condition=arm, commands=[],
                      previewSha256=revision['sha'], reviewImage=str(image_path.relative_to(HERE.parents[1])),
                      originalObjective=room['originalObjective'])
        start=perf_counter()
        try:
            record['review']=review(room['originalObjective'],png,'',record,
                                    rubric=contract,model=DEFAULT_MODEL,structured=True)
            record['status']='complete'
        except Exception as error:
            record.update(status='failed',error=str(error))
        record['elapsedMs']=round((perf_counter()-start)*1000)
        path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
        print(plan['id'],record['status'],flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one,(plan for plan in plans if arm != 'baseline' or not plan.get('control'))))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arm',choices=('baseline','reviewer-v2','reviewer-v3','reviewer-v4','reviewer-v5','reviewer-v6','reviewer-v7','reviewer-v8'))
    parser.add_argument('--study',type=Path,default=STUDY)
    parser.add_argument('--workers',type=int,default=3)
    args=parser.parse_args()
    run(args.arm,args.workers,args.study)
