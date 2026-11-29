"""Join fixed-image assessments to the saved blind attempts and QR calibration."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def report_data():
    plan = read(HERE / 'plan.json')
    scored = read(HERE / 'assessment.json')
    brief = ROOT / 'evaluation/engineering/explanation-brief'
    qr = read(brief / 'calibration-outcome.json')
    invitation = read(brief / 'calibration.json')
    assert qr['imageSha256'] == invitation['sha256']
    assert qr['engineeringPrediction'] == invitation['engineeringPrediction']
    assert datetime.fromisoformat(qr['recordedAt']) > datetime.fromisoformat(invitation['sealedAt'])
    rows = []
    for case in plan['cases']:
        source = ROOT / case['path']
        assert sha256(source.read_bytes()).hexdigest() == case['sha256']
        row = {k: case[k] for k in ('id', 'family', 'expected')}
        for arm in ('ordinary', 'trace'):
            folder = ROOT / 'evaluation/refinement/runs' / (case['id'] + '--claim-evidence-' + arm)
            record = read(folder / 'critic-attempt-1.json')
            assert record['sourceSha256'] == case['sha256']
            assert sha256((ROOT / record['image']).read_bytes()).hexdigest() == record['imageSha256']
            judgment = scored['cases'][case['id']][arm]
            assert record['status'] == 'complete' or not judgment['targetNamed']
            row[arm] = dict(**judgment, status=record['status'], elapsedMs=record['elapsedMs'],
                            tokens=record.get('usage', {}).get('total_tokens'))
        assert row['ordinary']['status'] == row['trace']['status'] == 'complete'
        rows.append(row)
    totals = {}
    for arm in ('ordinary', 'trace'):
        totals[arm] = dict(targetsNamed=sum(r[arm]['targetNamed'] for r in rows),
                           falseGeometryCalls=sum(r[arm]['falseGeometry'] for r in rows),
                           medianSeconds=round(median(r[arm]['elapsedMs'] for r in rows)/1000, 2))
    return dict(qr=dict(question=qr['question'], prediction=qr['engineeringPrediction'], decision=qr['readerDecision']),
                rows=rows, totals=totals, angleDegrees=scored['angleDegrees'], decision=scored['decision'],
                nextTest=scored['nextTest'], scope=plan['design'])


if __name__ == '__main__':
    print(json.dumps(report_data(), ensure_ascii=False, indent=2))
