"""Draw the two factor roles using the exact matrix in the QR review."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from export_trial import export
from review_studio import database, get, revision

ROOM = 'projection-qr-71d7e0fe12'
PARENT = 'shared-plane-8eb77bb11e'
REQUEST = 'e1f4b0c4-1b25-468b-9fb6-33f453bae61a'
QUESTION = 'Explain QR factorization geometrically.'


def build():
    room = get(ROOM)
    parent = next(r for r in room['revisions'] if r['id'] == PARENT)
    assert any(f['id'] == REQUEST and f['revision'] == PARENT for f in room['feedback'])
    values = parent['scene'][0]['data']
    matrix = np.array(values['A'])
    q = np.array(values['Q']) / np.sqrt(2)
    r = np.array(values['R']) * np.sqrt(2)
    assert np.allclose(q.T @ q, np.eye(2))
    assert np.allclose(q @ r, matrix)
    assert np.allclose(r, np.triu(r))
    assert np.allclose(matrix[:, 1] - r[0, 1]*q[:, 0], r[1, 1]*q[:, 1])
    panel = dict(op='panel', id='factor-roles', kind='vector', span='full', height=650,
                 headline='QR Factorization Rebuilds Columns', titleRole='subtitle',
                 title='Perpendicular Directions and Their Weights',
                 data=dict(A=values['A'], Q=values['Q'], R=values['R'], columns=matrix.T.tolist(),
                           directions=q.T.tolist(), secondParallel=(r[0,1]*q[:,0]).tolist()),
                 program=(HERE/'figure.js').read_text())
    output = HERE/'qr--local--factor-roles.json'
    record = dict(mode='offline', sourceBatch='qr-review-recovery', source='qr--luna--retry.json',
                  condition='factor roles editorial revision', originalQuestion=QUESTION,
                  basisRevision=PARENT, parentSha256=parent['sha'], readerRequest=REQUEST,
                  commands=[panel], layout={})
    export(record, output.with_suffix('.png'), layout=record['layout'])
    image = output.with_suffix('.png').read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    ident = 'factor-roles-' + digest[:10]
    record.update(imageSha256=digest, room=ROOM, revision=ident)
    output.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
    print(record['layout'])
    if any(p['clipped'] or p['overlapCount'] for p in record['layout']['panels']):
        raise ValueError('Resolve the label layout before registering this revision.')
    with database() as db:
        revision(db, ROOM, ident, PARENT, 'Connect each vector to its matrix column and show how multiplying Q by each column of R rebuilds A.',
                 'Local QR factor-role revision', [panel], image)
    print(ROOM, ident)


if __name__ == '__main__':
    build()
