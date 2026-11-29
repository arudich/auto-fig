"""Verify the matched image inputs and join review findings for the Sol report."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def report_data():
    plan = read(HERE / 'plan.json')
    assessment = read(HERE / 'assessment.json')
    cases = []
    for case in plan['cases']:
        source = ROOT / case['path']
        assert sha256(source.read_bytes()).hexdigest() == case['sha256']
        item = dict(topic=case['name'], question=case['question'])
        delivered = []
        for arm in ('generic', 'focused'):
            folder = ROOT / 'evaluation/refinement/runs' / (case['id'] + '--reader-question-' + arm)
            rec = read(folder / 'critic-attempt-1.json')
            assert rec['sourceSha256'] == case['sha256']
            assert sha256((ROOT / rec['image']).read_bytes()).hexdigest() == rec['imageSha256']
            assert json.loads(rec['prompt'])['readerRequest'] == (case['question'] if arm == 'focused' else '')
            item[arm] = dict(assessment['cases'][case['id']][arm], status=rec['status'], elapsedMs=rec['elapsedMs'])
            delivered.append((rec['imageSha256'], rec['instructions']))
        assert delivered[0] == delivered[1]
        cases.append(item)
    qr = read(ROOT / 'evaluation/engineering/qr-introduction/handoff.json')
    return dict(cases=cases, decision=assessment['decision'], scope=assessment['scope'], qr=qr,
                candidates=qr['images'])


if __name__ == '__main__':
    print(json.dumps(report_data(), ensure_ascii=False, indent=2))
