"""Build the editable L-BFGS reference and verify the geometry shown in it."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from export_trial import export
import review_studio


def worked_example():
    hessian = np.array([[1., 1.], [1., 4.]])
    current = np.array([-1., -1.])
    positions = np.array([[-2., -2.], [-2., -1.], current])
    steps = np.diff(positions, axis=0)
    changes = np.diff(positions @ hessian.T, axis=0)
    downhill = -hessian @ current
    pairs = list(zip(steps, changes))
    s, y = pairs[-1]
    scale = (s @ y) / (y @ y)

    # First loop. Start from the negative gradient so the result is a step.
    q = downhill.copy()
    coefficients = []
    residuals = []
    for s, y in reversed(pairs):
        alpha = (s @ q) / (s @ y)
        coefficients.append(alpha)
        q = q - alpha * y
        residuals.append(q)
        assert np.isclose(s @ q, 0)

    # The dense calculation is an independent check and supplies the comparison
    # panels. The two-loop calculation itself only needs vectors and dot products.
    inverse = scale * np.eye(2)
    directions = [inverse @ downhill]
    result = scale * q
    for (s, y), alpha in zip(pairs, reversed(coefficients)):
        rho = 1 / (s @ y)
        peel = np.eye(2) - rho * np.outer(y, s)
        inverse = peel.T @ inverse @ peel + rho * np.outer(s, s)
        assert np.allclose(inverse @ y, s) and np.min(np.linalg.eigvalsh(inverse)) > 0
        directions.append(inverse @ downhill)

        incoming = result
        beta = rho * (y @ incoming)
        trimmed = incoming - beta * s
        assert np.isclose(y @ trimmed, 0)
        result = trimmed + alpha * s

    def loss(point):
        return float(0.5 * point @ hessian @ point)

    trial_losses = [loss(current + step) for step in directions]
    assert np.allclose(coefficients, [2, .75]) and np.isclose(scale, .5)
    assert np.allclose(residuals[0], [0, 3]) and np.allclose(incoming, [-.375, .84375])
    assert np.allclose(result, inverse @ downhill)
    assert np.allclose(trial_losses, [4.5, .146484375, .03662109375])
    return dict(steps=steps.tolist(), slopes=changes.tolist(), b=downhill.tolist(),
                q=residuals[0].tolist(), r=incoming.tolist(), t=trimmed.tolist(), p=result.tolist(),
                directions=np.array(directions).tolist(), start=current.tolist(),
                loss=loss(current), endLoss=trial_losses)


def build():
    prompt = (HERE / 'prompt.md').read_text().strip()
    panel = dict(op='panel', id='curvature-map', kind='vector', span='full', height=1800,
                 headline='How L-BFGS Learns a Search Direction',
                 title='Two Remembered Steps on a Tilted Loss Surface', titleRole='subtitle',
                 program=(HERE / 'figure.js').read_text(), data=worked_example())
    scene = dict(authorship='Hand-authored Auto Fig reference candidate', originalObjective=prompt, commands=[panel])
    export(scene, HERE / 'lbfgs.png')
    (HERE / 'figure.json').write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n')


def register():
    # Use the existing PNG so the decision is always about the exact displayed bytes.
    image = (HERE / 'lbfgs.png').read_bytes()
    scene = json.loads((HERE / 'figure.json').read_text())
    room = 'lbfgs-reference-' + hashlib.sha256(image).hexdigest()[:12]
    with review_studio.database() as db:
        review_studio.create(db, room, 'L-BFGS Reference Candidate', scene['originalObjective'],
                             scene['authorship'], scene['commands'], image)
        review_studio.pin_objective(db, room, scene['originalObjective'])
    print(room)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register', action='store_true', help='Open a review room for the existing PNG and scene')
    args = parser.parse_args()
    if args.register:
        register()
    else:
        build()
