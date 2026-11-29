"""Prepare the data-reporting benchmark from pinned CSVs and deterministic library calls."""

import argparse
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from matplotlib.mlab import specgram
from PIL import Image

from . import second_batch

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / 'sources'
DATA = ROOT / 'data'
REFERENCES = ROOT / 'references'


def records(file):
    with file.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(line for line in stream if not line.startswith('#')))


def rounded(values, digits=5):
    return np.asarray(values).round(digits).tolist()


def penguins():
    species = ['Adélie', 'Chinstrap', 'Gentoo']
    points = []
    for row in records(SOURCES / 'penguins.csv'):
        x, y = row['bill_length_mm'], row['bill_depth_mm']
        if 'NA' not in (x, y):
            group = species.index(row['species'].replace('Adelie', 'Adélie'))
            points.append([float(x), float(y), group])
    assert [sum(p[2] == i for p in points) for i in range(3)] == [151, 68, 123]
    array = np.array(points)
    fits, slopes = [], []
    for group in [array, *(array[array[:, 2] == i] for i in range(3))]:
        x, y = group.T[:2]
        slope, intercept = np.polyfit(x, y, 1)
        ends = np.array([x.min(), x.max()])
        fits.append(rounded(np.column_stack([ends, slope * ends + intercept])))
        slopes.append(float(slope))
    assert slopes[0] < 0 and all(value > 0 for value in slopes[1:])
    return dict(species=species, points=points, fits=fits), dict(
        plottedRows=342, missingBillPairs=2, regressionSlopes=rounded(slopes))


def mauna_loa():
    rows = [row for row in records(SOURCES / 'co2-mm-mlo.csv')
            if (2021, 1) <= (int(row['year']), int(row['month'])) <= (2026, 10)]
    assert [(int(row['year']), int(row['month'])) for row in rows] == [
        (2021 + i // 12, 1 + i % 12) for i in range(70)]
    series = [[float(row[key]) for key in ('decimal date', 'average', 'deseasonalized', 'unc')]
              for row in rows]
    assert series[0][1:] == [415.49, 415.23, .16] and series[-1][1:] == [426.69, 429.98, .13]
    assert all(row[1] > 0 and row[2] > 0 and row[3] > 0 for row in series)
    # Independently check each prepared value against its location in the pinned
    # 800 × 600 NOAA chart. Coordinates and spacings come from its axis ticks.
    with Image.open(REFERENCES / 'mauna-loa-co2.png') as image:
        rgb = np.array(image.convert('RGB'))
    red, green, blue = rgb.transpose(2, 0, 1)
    errors = []
    for col, mask in ((1, (red > 170) & (green < 65) & (blue < 65)),
                      (2, (rgb < 80).all(axis=2))):
        ys, xs = np.nonzero(mask[75:534, 99:759])
        ink = np.column_stack([xs+99, ys+75])
        projected = np.array([[126.2+(row[0]-2021)*104.3, 530.5-(row[col]-412.5)*22.08]
                              for row in series])
        largest = np.sqrt(((projected[:, None]-ink[None, :])**2).sum(axis=2).min(axis=1)).max()
        assert largest < 1.5
        errors.append(round(float(largest), 2))
    return dict(series=series), dict(
        months=len(series), first='2021-01', last='2026-10',
        lastObservedPpm=series[-1][1], adjustedChangePpm=round(series[-1][2]-series[0][2], 2),
        maxReferenceTraceErrorPixels=errors)


def old_faithful():
    with gzip.open(SOURCES / 'faithfuld.csv.gz', 'rt', newline='') as stream:
        rows = list(csv.DictReader(stream))
    raw = {(float(row['waiting']), float(row['eruptions'])): float(row['density']) for row in rows}
    waiting = sorted({x for x, _ in raw})
    eruption = sorted({y for _, y in raw})
    assert len(waiting) == len(eruption) == 75 and len(rows) == len(raw) == 75**2
    grid = np.array([[raw[x, y] for x in waiting] for y in eruption])
    scale = 10**8
    packed = np.rint(grid * scale).astype(int)
    error = abs(grid - packed / scale).max()
    assert error <= .5/scale + 1e-15
    # Sample the center of every cell in the published heatmap. The plot's
    # blue channel increases with density, so this also checks axis orientation.
    with Image.open(REFERENCES / 'old-faithful-density.png') as image:
        rgb = np.array(image.convert('RGB'),dtype=int)
    colored = rgb[:,:,2] - rgb[:,:,0] > 20
    columns = np.flatnonzero(colored.sum(axis=0) > rgb.shape[0]*.7)
    rows_in_figure = np.flatnonzero(colored[:,columns].sum(axis=1) > len(columns)*.9)
    x = np.linspace(columns[0], columns[-1]+1, 151)[1::2].astype(int)
    y = np.linspace(rows_in_figure[0], rows_in_figure[-1]+1, 151)[1::2].astype(int)
    intensity = rgb[y[:,None], x[None,:], 2][::-1]
    correlation = float(np.corrcoef(intensity.ravel(), grid.ravel())[0, 1])
    assert correlation > .99
    peaks = []
    for low, high in [(40, 65), (70, 96)]:
        cols = [i for i, value in enumerate(waiting) if low <= value <= high]
        r, c = np.unravel_index(grid[:, cols].argmax(), (75, len(cols)))
        peaks.append([waiting[cols[c]], eruption[r]])
    return dict(waitingMinutes=rounded(waiting, 10), eruptionMinutes=rounded(eruption, 10),
                density=packed.tolist(), densityScale=scale), dict(
        cells=grid.size, maxDensityError=float(error), peakCoordinates=rounded(peaks, 3),
        referenceRasterCorrelation=round(correlation, 5))


def k_means():
    rng = np.random.default_rng(381)
    points = np.vstack([rng.normal(center, spread, (22, 3)) for center, spread in (
        ([-3.0, -1.3, .5], [.67, .64, .57]),
        ([2.9, -1.0, 2.8], [.62, .72, .58]),
        ([.65, 3.7, -1.8], [.74, .62, .52]),
    )]).round(4)
    centers = points[[0, 2, 13]]
    states = []
    earlier = None
    for iteration in range(30):
        squared = ((points[:, None, :] - centers[None, :, :])**2).sum(axis=2)
        labels = squared.argmin(axis=1)
        assert len(set(labels)) == 3
        inertia = float(squared[np.arange(len(points)), labels].sum())
        changed = None if earlier is None else int(np.count_nonzero(earlier != labels))
        states.append(dict(centers=rounded(centers, 6), labels=labels.tolist(),
                           inertia=round(inertia, 5), changed=changed))
        if earlier is not None and changed == 0:
            break
        centers = np.array([points[labels == i].mean(axis=0) for i in range(3)])
        earlier = labels
    assert states[-1]['changed'] == 0 and len(states) >= 4
    assert all(a['inertia'] >= b['inertia'] for a, b in zip(states, states[1:]))
    assert [states[-1]['labels'].count(i) for i in range(3)] == [22]*3
    return dict(points=points.tolist(), states=states), dict(
        points=len(points), lastIteration=iteration, trajectoryLengths=rounded(
            np.linalg.norm(np.diff(np.array([s['centers'] for s in states]),axis=0),axis=2).sum(axis=0)),
        inertia=[s['inertia'] for s in states], finalSizes=[22, 22, 22])


def spectrogram():
    rate, duration, nfft, overlap = 320, 4.8, 128, 96
    time = np.arange(round(rate * duration)) / rate
    # Frequency is the derivative of phase measured in cycles.
    up = 13*time + 4*time**2
    down = 59*time - 4.5*time**2
    signal = np.sin(2*np.pi*up) + .8*np.sin(2*np.pi*down)
    signal += .035*np.random.default_rng(93).standard_normal(len(time))
    power, freqs, bins = specgram(signal, NFFT=nfft, Fs=rate, noverlap=overlap)
    visible = freqs <= 80
    db = 10*np.log10(np.maximum(power[visible], 1e-12))
    return dict(sampleRateHz=rate, samples=rounded(signal,4), seconds=rounded(bins,3),
                frequencyHz=freqs[visible].tolist(), powerDeciDb=np.rint(db*10).astype(int).tolist(),
                windowSamples=nfft, overlapSamples=overlap), dict(
        spectrogramShape=list(db.shape), crossingSeconds=round((59-13)/(8+9),3),
        frequencyBinHz=rate/nfft, timeHopSeconds=(nfft-overlap)/rate)


BUILDERS = {
    'penguin-bill-trends': penguins,
    'mauna-loa-co2': mauna_loa,
    'old-faithful-density': old_faithful,
    'kmeans-3d-trajectory': k_means,
    'crossing-chirps': spectrogram,
    'census-age-pyramid': lambda: second_batch.age_sex(SOURCES),
    'reliability-with-censoring': lambda: second_batch.survival_test(SOURCES),
    'karate-club-links': lambda: second_batch.club_network(SOURCES),
    'advected-square-pulse': lambda: second_batch.advection(SOURCES),
    'swarm-obstacle-routes': lambda: second_batch.swarm_paths(SOURCES),
}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode()


def build(verify):
    cases = json.loads((ROOT / 'cases.json').read_bytes())
    assert set(cases) == set(BUILDERS)
    evidence = {}
    for name, make in BUILDERS.items():
        data, checks = make()
        raw = encode(data)
        path = DATA / f'{name}.json'
        ref = REFERENCES / f'{name}.png'
        if not verify:
            path.write_bytes(raw)
            if cases[name]['reference']['kind'] == 'local':
                from .reference import draw_reference
                draw_reference(name, data, ref)
        else:
            if path.read_bytes() != raw:
                raise ValueError(f'{name} differs from its prepared data.')
        with Image.open(ref) as image:
            image.verify()
        evidence[name] = dict(
            inputBytes=len(raw),
            dataSha256=sha256(raw).hexdigest(),
            referenceSha256=sha256(ref.read_bytes()).hexdigest(),
            sources={file:sha256((SOURCES/file).read_bytes()).hexdigest() for file in cases[name]['sourceFiles']},
            checks=checks)
        print(name, len(raw), checks)
    manifest = ROOT / 'evidence.json'
    if verify:
        if json.loads(manifest.read_bytes()) != evidence:
            raise ValueError('Prepared benchmark evidence differs from the recorded checks.')
    else:
        manifest.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Check the pinned files without rewriting them.')
    build(parser.parse_args().verify)
