"""Two one-variable controls on the reader's six-node example."""
import json
from pathlib import Path

import numpy as np

from diffusion_view import simulate


def measure():
    root = Path(__file__).resolve().parents[1]
    panel = json.loads((root/'diffusion-marked-ticks/bottleneck--luna--current.json').read_text())['commands'][0]
    original = panel['edges']
    uniform = [[a,b,.3] for a,b,_ in original]
    cases = []
    for name,edges in [('Original weak bridge',original),('One equal-rate bridge',uniform),
                       ('Three equal-rate bridges',uniform+[['A','F',.3],['B','E',.3]])]:
        names,initial,weights,dt,_,ticks,series = simulate(dict(panel,edges=edges))
        left,right = [[names.index(node) for node in group] for group in panel['groups']]
        threshold = abs(initial[left].mean()-initial[right].mean())/2
        x = initial.copy()
        data = []
        half = None
        # An independent edge-by-edge synchronous update checks both the plotted
        # curves and the first threshold crossing, including between sampled ticks.
        for tick in range(max(120,int(ticks[-1]))+1):
            gap = abs(x[left].mean()-x[right].mean())
            spread = max(np.ptp(x[left]),np.ptp(x[right]))
            if tick<=12:
                data.append(dict(seconds=tick,between=round(float(gap),4),within=round(float(spread),4),
                                 levels={n:round(float(v),4) for n,v in zip(names,x)}))
            if half is None and gap<=threshold:
                half=tick
            if tick in ticks:
                np.testing.assert_allclose(x,series[ticks==tick][0],atol=1e-10)
            np.testing.assert_allclose(x.sum(),initial.sum(),atol=1e-10)
            nxt=x.copy()
            for a,b,w in edges:
                i,j=names.index(a),names.index(b)
                flow=dt*w*(x[i]-x[j])
                nxt[i]-=flow
                nxt[j]+=flow
            x=nxt
        cases.append(dict(name=name,links=edges,firstSecondAtOrBelowHalf=half,trace=data))
    return dict(cases=cases,groups=panel['groups'],initial=panel['pulse'],intervalSeconds=panel['dt'],
                measure='absolute difference between the mean temperatures of the two groups',
                next='When explaining a structural effect, keep the local update rule fixed.')
