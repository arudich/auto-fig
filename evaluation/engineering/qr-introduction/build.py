"""Revise the QR reading order using the existing worked example and projection renderer."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from export_trial import export
from projection import components
from review_studio import database, get, revision

BRIEF = HERE.parent / 'explanation-brief'
EDITORIAL_CHANGE = 'Introduce A, Q, and R on the example before comparing the two second columns.'


def build():
    initial = json.loads((BRIEF / 'calibration.json').read_text())
    source = json.loads((ROOT / initial['image']).with_suffix('.json').read_text())
    parent = get(initial['room'], initial['revision'])
    if hashlib.sha256(parent).hexdigest() != initial['sha256']:
        raise ValueError('The original QR revision has changed.')
    old, = source['commands']
    a1 = old['cases'][0]['axis']
    a2 = old['cases'][0]['vector']
    q1, q2, along, across = components(a1, a2)
    assert np.allclose(along*q1 + across*q2, a2)
    assert np.allclose([along, across], np.sqrt(2))
    new_a2 = np.array(old['cases'][1]['vector'])
    assert np.allclose(new_a2, np.array(a1)+a2)
    assert np.allclose(components(a1, new_a2)[2:], [2*along, across])

    intro = dict(op='panel', kind='vector', id='qr-intro', height=464, span='full',
                 title='QR Describes Columns in Perpendicular Directions',
                 headline='QR Describes Columns in Perpendicular Directions',
                 data=dict(a1=a1, a2=a2, q1=q1.tolist(), q2=q2.tolist(),
                           coefficient1=along, coefficient2=across),
                 program=(HERE / 'panel.js').read_text())
    compare = dict(old, title='Add the First Column to the Second',
                   key='Only the coordinate along q₁ changes. Both unit directions stay fixed.',
                   along='Along q₁  ·  r₁₂', across='Along q₂  ·  r₂₂', unit='')
    compare.pop('headline')
    report = dict(mode='offline', sourceBatch=BRIEF.name, source=Path(initial['image']).with_suffix('.json').name,
                  condition='reading-order revision', parentSha256=initial['sha256'], commands=[intro, compare],
                  editorialChange=EDITORIAL_CHANGE, originalQuestion=initial['question'])
    out = HERE / 'qr--local--reading-order.json'
    export(report, out.with_suffix('.png'))
    image = out.with_suffix('.png').read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    report.update(imageSha256=digest)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    ident = 'reading-order-' + digest[:10]
    with database() as db:
        revision(db, initial['room'], ident, initial['revision'], EDITORIAL_CHANGE,
                 'Local QR reading-order revision', report['commands'], image)
    print(initial['room'], ident)


if __name__ == '__main__':
    build()
