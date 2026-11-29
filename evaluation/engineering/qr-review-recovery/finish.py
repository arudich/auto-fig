"""Render a checked local recovery of the saved QR request."""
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

recovery = json.loads((HERE / 'review-outcome.json').read_text())
room = get(recovery['room'])
source = next(r for r in room['revisions'] if r['id'] == recovery['revision'])
intro, compare = source['scene']
axis = compare['cases'][0]['axis']
a2 = compare['cases'][0]['vector']
q1, q2, along, across = components(axis, a2)
A = np.column_stack((axis, a2))
Q = np.column_stack((q1, q2))
R = Q.T @ A
root2 = np.sqrt(2)
assert np.allclose(Q.T @ Q, np.eye(2))
assert np.allclose(Q @ R, A)
assert np.allclose(along*q1 + across*q2, a2)
assert np.allclose(R / root2, np.round(R / root2))
assert np.allclose(Q * root2, np.round(Q * root2))
data = dict(columns=A.T.tolist(), basis=Q.T.tolist(), along=(along*q1).tolist(),
            A=A.tolist(), Q=np.rint(root2*Q).astype(int).tolist(), R=np.rint(R/root2).astype(int).tolist())
title = 'QR Factorization Rewrites Columns Using Perpendicular Directions'
panel = dict(intro, headline=title, title=title, height=468, data=data,
             program=(HERE/'shared-plane.js').read_text())
record = dict(mode='offline', sourceBatch=HERE.name, source='qr--luna--retry.json',
              condition='local edit of the saved QR request', commands=[panel, compare],
              parentSha256=source['sha'], originalRequestId=recovery['request'])
p = HERE/'qr--local--shared-plane.json'
export(record,p.with_suffix('.png'))
image=p.with_suffix('.png').read_bytes()
digest=hashlib.sha256(image).hexdigest()
ident='shared-plane-'+digest[:10]
record.update(imageSha256=digest, room=room['id'], revision=ident)
p.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
with database() as db:
    revision(db,room['id'],ident,source['id'],'Local recovery of the saved request: full title, matrices, and one shared coordinate plane.',
             'Local QR recovery',record['commands'],image)
print(room['id'],ident)
