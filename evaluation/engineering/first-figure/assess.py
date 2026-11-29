"""Score the first plate rather than the eventual scene, using saved pixel grades."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(name):
    return json.loads((HERE / name).read_bytes())


def data():
    plan = read('plan.json')
    schedule = read('schedule.json')
    assert schedule['plan'] == plan
    cells = {(c['row']['id'],c['condition']):c for c in schedule['cells']}
    with (HERE/'reviews.csv').open() as table:
        grades = {(r['topic'],r['condition']):r for r in csv.DictReader(table)}
    rows = []
    for topic in plan['topics']:
        row = dict(topic=cells[topic,'current']['row']['title'])
        for arm in plan['arms']:
            cell = cells[topic,arm]
            name = f'{topic}--luna--{arm}.json'
            d = read(name)
            assert d['instructionsSha256'] == cell['instructionsSha256']
            assert sha256((HERE/'contracts'/(d['instructionsSha256']+'.txt')).read_bytes()).hexdigest() == d['instructionsSha256']
            assert d['prompt'] == cell['row']['prompt'] and d['status'] != 'running'
            first = d.get('firstFigure', {})
            path = HERE / first['path'] if first.get('path') else None
            grade = grades[topic,arm]
            assert (HERE.parent/grade['png'] if grade['png'] else None) == path
            assert not path or sha256(path.read_bytes()).hexdigest() == first['sha256']
            score = [int(grade[k]) for k in ('fidelity_0_2','evidence_0_2','legibility_0_2')]
            layouts = first.get('layout', {}).get('panels', [])
            label_failure = any(p['clipped'] or p['overlapCount'] for p in layouts)
            row[arm] = dict(usable=bool(path and score[:2]==[2,2] and score[2]>=1 and not label_failure),
                            status='complete' if d['status']=='complete' and path else 'partial' if path else 'missing',
                            firstMs=d.get('firstRenderedPanelMs'), totalMs=d.get('elapsedMs'),
                            providerDeclined='flagged as potentially violating' in d.get('error',''),
                            labelGuardFailed=label_failure, auditPanels=len(layouts),
                            record=str((HERE/name).relative_to(ROOT)),
                            image=str(path.relative_to(ROOT)) if path else None,
                            finding=grade['review'])
        rows.append(row)

    comparison = {}
    paired = [row for row in rows if all(row[arm]['firstMs'] is not None for arm in plan['arms'])]
    for arm in plan['arms']:
        x = [row[arm] for row in rows]
        comparison[arm] = dict(**dict(Counter(r['status'] for r in x)), usable=sum(r['usable'] for r in x),
                                labelGuardFailed=sum(r['labelGuardFailed'] for r in x),
                                providerDeclined=sum(r['providerDeclined'] for r in x),
                                medianPairedFirstSeconds=round(median(r[arm]['firstMs'] for r in paired)/1000,2))
    controls = [json.loads(p.read_bytes()) for p in HERE.glob('*--local--boundary.json')]
    graphics = [p for p in HERE.glob('*--local--rectangle.png')]
    clipped = sum(any(p['clipped'] for p in json.loads(image.with_suffix('.json').read_bytes())['layout']['panels'])
                  for image in graphics)
    replays=dict(earlyStopCases=len(controls),earlyStops=sum(r['passed'] for r in controls),
                 recoveredFigures=len(graphics), recoveredWithClippedLabels=clipped)
    examples=[dict(key=k,path=str(p.relative_to(ROOT))) for k,p in (
        ('Current Harness · Charging Station Boundary',HERE/'voronoi--luna--current.png'),
        ('Single Plate · Windowing',HERE/'windowing--luna--single-plate.png'),
        ('Local Recovery · Advection',HERE/'cfl--local--rectangle.png'),
        ('Local Recovery · Cluster Membership',HERE/'cluster-membership--local--rectangle.png'))]
    assert all((ROOT/e['path']).is_file() for e in examples)
    return dict(rows=rows, comparison=comparison, pairsWithRenderedFirst=len(paired), cases=len(rows),
                wallSeconds=read('batch.json')['wallSeconds'], replays=replays,
                decision='Keep the current drawing contract. Ship deterministic first-figure delivery and renderer fixes.',
                browser='Studio and comparison both keep an accepted panel after a response error. The companion Chrome test exercises the real rendering and history controls.',
                nextExperiment='Separate model generation from drawing validation. Use exact first-plate measurements to test a compact structured response with fallback against the current contract.',
                candidates=examples)


if __name__ == '__main__':
    print(json.dumps(data(),ensure_ascii=False,indent=2))
