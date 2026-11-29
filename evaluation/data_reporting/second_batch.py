"""Prepare the second group of reporting cases from frozen sources."""

import ast
import csv
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from PIL import Image


def age_sex(sources):
    with ZipFile(sources / 'census-da-table-1a.xlsx') as workbook:
        strings = [''.join(cell.itertext())
                   for cell in ET.fromstring(workbook.read('xl/sharedStrings.xml'))]
        sheet = ET.fromstring(workbook.read('xl/worksheets/sheet1.xml'))
    groups = {}
    ages = None
    for row in sheet.find('{*}sheetData'):
        cells = {}
        for cell in row:
            value = cell.find('{*}v')
            if value is not None and value.text is not None:
                column = re.match(r'[A-Z]+', cell.get('r'))[0]
                cells[column] = strings[int(value.text)] if cell.get('t') == 's' else value.text
        label = cells.get('A')
        if label in ('Male', 'Female'):
            ages = groups[label] = []
        elif ages is not None and label and label.isdecimal():
            # Match the source pyramid through age 84. The workbook groups
            # everyone 85 and older while the source slide separates those ages.
            assert int(label) == len(ages)
            ages.append(int(cells['D'])+int(cells['G']))
    male, female = groups['Male'], groups['Female']
    assert len(male) == len(female) == 85
    with Image.open(sources / 'census-da-published.png') as slide:
        rgb = np.asarray(slide.convert('RGB').resize((1200,675)),dtype=int)
    expected, observed = [], []
    for age,(m,f) in enumerate(zip(male,female)):
        red, green, blue = rgb[round(525.25-age*3.761),275:990].T
        left = 275+np.flatnonzero((blue-red>45)&(green-red>25))[0]
        right = 275+np.flatnonzero((green-blue>65)&(green-red>20))[-1]
        expected.extend((632-.1188*m,632+.1188*f))
        observed.extend((left,right))
    maximum = float(np.abs(np.array(expected)-observed).max())
    assert maximum < 4.5
    return dict(ages=list(range(85)), maleThousands=male, femaleThousands=female), dict(
        ageGroups=85, malePeakAge=int(np.argmax(male)), femalePeakAge=int(np.argmax(female)),
        maxPublishedBarEndpointErrorPx=round(maximum,2),
        femaleMaleRatioAt84=round(female[-1]/male[-1],3))


def survival_test(sources):
    with (sources / 'nist-apr413-events.csv').open(newline='') as stream:
        events = [[int(row[key]) for key in ('hour', 'failed', 'censored')]
                  for row in csv.DictReader(stream)]
    initial = at_risk = sum(failed + censored for _, failed, censored in events)
    survival = 1.
    variance = 0.
    estimates = [[0, survival, 1., 1., at_risk]]
    for hour, failed, censored in events:
        variance += failed/(at_risk*(at_risk-failed))
        survival *= 1 - failed/at_risk
        radius = 1.95996398454*np.sqrt(variance)
        lower, upper = survival*np.exp([-radius,radius])
        estimates.append([hour, round(survival,8), round(float(lower),8),
                          round(float(min(1,upper)),8), at_risk])
        at_risk -= failed + censored
    assert initial == 20 and at_risk == 0
    assert [row[:2] for row in estimates[-2:]] == [[386, .5], [500, .5]]
    with Image.open(sources / 'apr413_r01.gif') as image:
        black = np.asarray(image.convert('L')) < 100
    errors = []
    for a,b in zip(estimates,estimates[1:]):
        midpoint = 93 + .908*(a[0]+b[0])/2
        for value in a[1:4]:
            y = round(484 - 375.5*value)
            x = round(midpoint)
            distance = min(abs(d) for d in range(-8,9) if black[y+d,x-4:x+5].any())
            errors.append(distance)
    assert max(errors) <= 3
    return dict(events=events, estimates=estimates, initialUnits=initial), dict(
        failures=10, censored=10, lastFailureHours=386, endHours=500, survivalAtEnd=.5,
        finalInterval=estimates[-1][2:4], maxPublishedTraceErrorPx=max(errors))


def club_network(sources):
    # Read only the matrix and membership literals from the upstream program.
    # NetworkX inserts each positive entry in row order into an undirected graph.
    module = ast.parse((sources / 'networkx-social.py.txt').read_text())
    function = next(node for node in module.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'karate_club_graph')
    literals = {target.id: ast.literal_eval(node.value)
                for node in function.body if isinstance(node, ast.Assign)
                for target in node.targets if isinstance(target, ast.Name)
                and target.id in ('club1', 'zacharydat')}
    matrix = np.array([list(map(int, line.split())) for line in literals['zacharydat'].splitlines()])
    assert matrix.shape == (34, 34) and not np.any(matrix.diagonal())
    edges = {(min(i,j), max(i,j)): int(matrix[i,j]) for i,j in zip(*np.nonzero(matrix))}
    groups = np.array([0 if i in literals['club1'] else 1 for i in range(34)])
    links = [[int(i), int(j), w] for (i,j), w in sorted(edges.items())]
    between = sum(bool(groups[i] != groups[j]) for i,j,_ in links)
    assert len(links) == 78 and between == 11

    # A fixed force-directed layout supplies optional coordinates to both the
    # prompt and reference. Edge weights stay available as data.
    adjacency = (matrix > 0) | (matrix.T > 0)
    xy = np.random.default_rng(54).normal(0,.25,(34,2))
    spacing = 1/np.sqrt(len(xy))
    for temperature in np.linspace(.11,.001,120):
        offset = xy[:,None,:]-xy[None,:,:]
        distance = np.maximum(.01,np.linalg.norm(offset,axis=2))
        force = np.einsum('ijk,ij->ik',offset,spacing**2/distance**2-adjacency*distance/spacing)
        xy += temperature*force/np.maximum(.01,np.linalg.norm(force,axis=1)[:,None])
    xy -= xy.mean(axis=0)
    xy /= np.abs(xy).max()
    return dict(clubs=['Mr. Hi','Officer'], members=groups.tolist(), links=links,
                layout=xy.round(5).tolist()), dict(
        members=34, clubSizes=np.bincount(groups).tolist(), links=len(links),
        withinClubLinks=len(links)-between, crossClubLinks=between)


def advection(sources):
    cells, steps, courant = 96, 60, .4
    x = (np.arange(cells)+.5)/cells
    initial = np.zeros(cells)
    initial[14:33] = 1
    upwind, lax = initial.copy(), initial.copy()
    for _ in range(steps):
        upwind -= courant*(upwind-np.roll(upwind,1))
        left, right = np.roll(lax,1), np.roll(lax,-1)
        lax += -.5*courant*(right-left)+.5*courant**2*(left-2*lax+right)
    shift = steps*courant
    exact = np.roll(initial, int(shift))
    assert shift == int(shift) and np.allclose([upwind.sum(),lax.sum()],exact.sum())
    assert 0 <= upwind.min() < upwind.max() < 1 and lax.min() < 0 < 1 < lax.max()
    return dict(x=x.round(8).tolist(), initial=initial.astype(int).tolist(),
                exact=exact.astype(int).tolist(), upwind=upwind.round(8).tolist(),
                laxWendroff=lax.round(8).tolist(), steps=steps, courant=courant), dict(
        cells=cells, shiftCells=int(shift), mass=round(float(exact.sum()/cells),8),
        upwindMaximum=round(float(upwind.max()),6),
        laxWendroffRange=[round(float(lax.min()),6),round(float(lax.max()),6)])


def swarm_paths(sources):
    start, goal = [-4,0], [4,0]
    obstacles = np.array([[-1.3,.25,1.14],[1.35,-.15,1.03]])
    waypoint_x = np.array([-2.,2.])
    minimum = .20
    rng = np.random.default_rng(612)
    current = rng.uniform(-.36,.36,(14,2))
    velocity = rng.uniform(-.47,.47,current.shape)
    best = current.copy()
    best_score = np.full(len(current),np.inf)
    history, snapshots = [], []

    def measure(coordinates):
        middle = np.stack([np.broadcast_to(waypoint_x,coordinates.shape),coordinates],axis=-1)
        ends = np.broadcast_to(np.array([start,goal]),(len(coordinates),2,2))
        paths = np.concatenate([ends[:,:1],middle,ends[:,1:]],axis=1)
        delta = np.diff(paths,axis=1)
        offset = obstacles[None,None,:,:2]-paths[:,:-1,None,:]
        along = (offset*delta[:,:,None,:]).sum(axis=-1)/(delta**2).sum(axis=-1)[:,:,None]
        nearest = delta[:,:,None,:]*np.clip(along,0,1)[:,:,:,None]
        clearance = (np.linalg.norm(offset-nearest,axis=-1)-obstacles[:,2]).min(axis=(1,2))
        length = np.linalg.norm(delta,axis=-1).sum(axis=1)
        return length, clearance

    first_feasible = None
    for i in range(41):
        length, clearance = measure(current)
        score = length+np.where(clearance>=minimum,0,50+30*(minimum-clearance))
        improved = score < best_score
        best[improved], best_score[improved] = current[improved], score[improved]
        leader = best[np.argmin(best_score)].copy()
        lead_length, lead_clearance = (result[0] for result in measure(leader[None,:]))
        feasible = int((clearance>=minimum).sum())
        if lead_clearance>=minimum and first_feasible is None:
            first_feasible = i
        history.append([round(float(lead_length),5), round(float(lead_clearance),5), feasible])
        if i in (0,first_feasible,40):
            snapshots.append(dict(step=i,candidates=current.round(5).tolist(),leader=leader.round(5).tolist()))
        velocity = (.68*velocity+1.35*rng.random(current.shape)*(best-current)
                    +1.45*rng.random(current.shape)*(leader-current))
        current = np.clip(current+velocity,-2.7,2.7)
    assert first_feasible not in (None,0,40) and history[-1][0] < history[first_feasible][0]
    return dict(start=start,goal=goal,obstacles=obstacles.tolist(),waypointX=waypoint_x.tolist(),
                minimumClearance=minimum,history=history,snapshots=snapshots), dict(
        particles=len(current),firstFeasibleStep=first_feasible,
        firstFeasibleLength=history[first_feasible][0],finalLength=history[-1][0],
        finalClearance=history[-1][1])
