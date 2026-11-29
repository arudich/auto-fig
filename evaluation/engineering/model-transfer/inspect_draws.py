"""Prepare model- and contract-masked image packets and bind scores to source runs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from secrets import SystemRandom

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACKET = ROOT / '.local/model-transfer-grading'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def specimen_image(report, specimen):
    return report.parent / specimen['image'] if 'image' in specimen else report.with_suffix('.png')


def prepare():
    PACKET.mkdir(parents=True, exist_ok=True)
    key_file = PACKET / 'key.json'
    key = read(key_file) if key_file.is_file() else {}
    plan = read(HERE / 'plan.json')
    cases = plan.get('comparisons') or {t: [(plan['model'], arm) for arm in plan['arms']] for t in plan['topics']}
    for topic, arms in cases.items():
        paths = [HERE / f'{topic}--{model}--{arm}.json' for model, arm in arms]
        if any(not p.is_file() or read(p)['status'] == 'running' for p in paths):
            continue
        if not any(case.startswith(topic + '-') for case in key):
            SystemRandom().shuffle(paths)
            for index, path in enumerate(paths):
                if plan.get('captureFirst'):
                    first = read(path).get('firstFigure', {})
                    image = HERE / first.get('path', path.stem + '-missing.png')
                    assert not image.is_file() or digest(image) == first['sha256']
                else:
                    image = path.with_suffix('.png')
                has_image = image.is_file()
                key[f'{topic}-{chr(65+index)}'] = dict(record=path.name, recordSha256=digest(path),
                                                      image=image.name, imageSha256=digest(image) if has_image else None)
        for name, specimen in key.items():
            if not name.startswith(topic + '-'):
                continue
            report = HERE / specimen['record']
            image = specimen_image(report, specimen)
            assert digest(report) == specimen['recordSha256']
            if specimen['imageSha256']:
                assert digest(image) == specimen['imageSha256']
                with Image.open(image) as original:
                    raster = original.convert('RGB')
                    raster.thumbnail((680, 920))
                    raster.save(PACKET / f'{name}.jpg', quality=88)
            print(name, 'available' if specimen['imageSha256'] else 'no image')
    key_file.write_text(json.dumps(key, indent=2)+'\n')


def join():
    key = read(PACKET / 'key.json')
    grades = read(HERE / 'masked-grades.json')
    if set(key) != set(grades):
        raise ValueError('Grade each masked image exactly once.')
    fields = ['batch','topic','model','condition','fidelity_0_2','evidence_0_2','legibility_0_2','png','review']
    with (HERE / 'reviews.csv').open('w', newline='') as output:
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(fields)
        for name, entry in key.items():
            record = HERE / entry['record']
            image = specimen_image(record, entry)
            assert digest(record) == entry['recordSha256']
            assert (digest(image) if image.is_file() else None) == entry['imageSha256']
            topic, model, arm = record.stem.split('--')
            rating, finding = grades[name]
            if len(rating) != 3 or any(type(n) is not int or n not in (0,1,2) for n in rating):
                raise ValueError('Use three 0–2 engineering grades.')
            if not image.is_file() and any(rating):
                raise ValueError('A missing figure gets zero.')
            writer.writerow([HERE.name,topic,model,arm,*rating,
                             str(image.relative_to(HERE.parent)) if image.is_file() else '',finding])
    (HERE / 'grading-key.json').write_text(json.dumps(key,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['prepare','join'])
    parser.add_argument('--study',type=Path,default=HERE)
    stages = {'prepare': prepare, 'join': join}
    args = parser.parse_args()
    HERE = args.study.resolve()
    PACKET = ROOT / '.local' / (HERE.name + '-grading')
    stages[args.stage]()
