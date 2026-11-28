"""Supply only source-derived measurements and verified image references to the report."""
import hashlib
from collections import Counter
from pathlib import Path
from PIL import Image
from evaluation.learning.coverage import ROOT, manifest, read

BATCH = ROOT / 'evaluation/engineering/native-sheet'
OPENING = ROOT / 'evaluation/feedback/opening'
QUEUE = ROOT / 'evaluation/grader/pulse-alignment/queue.json'


def report_data():
    plan = read(BATCH / 'plan.json')
    cells = []
    for stage in ('development','validation'):
        for case in plan[stage]:
            for arm in plan['arms']:
                file = BATCH / f'{case}--luna--{arm}.json'
                run = read(file)
                cells.append(dict(stage=stage, case=case, arm=arm, complete=run['status']=='complete' and file.with_suffix('.png').exists(),
                                  firstSeconds=round(run['firstRenderedPanelMs']/1000,1) if run.get('firstRenderedPanelMs') else None))
    assessment = read(OPENING / 'assessment.json')['cases']
    checks = {arm:dict(Counter(row[arm] for row in assessment.values())) for arm in ('full','opening','reconstruct')}
    queue = read(QUEUE)[0]
    examples = []
    for label,item in zip(('Revision 1','Revision 2'),queue['images']):
        img = ROOT / item['path']
        if hashlib.sha256(img.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Comparison image changed')
        with Image.open(img) as im:
            examples.append(dict(key=label,path=item['path'],width=im.width,height=im.height))
    split = manifest()
    repair = read(ROOT/'evaluation/engineering/measured-repair/assessment.json')
    scans = [read(p) for p in (ROOT/'evaluation/engineering/label-bounds').glob('*.json')]
    measured = [r for r in scans if r['status']=='complete' and r['sourcePngSha256']==r['replayedPngSha256']]
    return dict(labelAudit=dict(pixelIdentical=len(measured),
                                flagged=sum(any(p['overlapCount'] or p['clipped'] for p in r['layout']['panels']) for r in measured),
                                bootstrapBefore=repair['baseline'],bootstrapAfter=repair['edit']),
                cells=cells, reviewer=checks, examples=examples,
                originalExact=len(split['previouslyExact']), newExact=len(set(row['case'] for row in cells)-set(split['previouslyExact'])),
                split=dict(Counter(split['assignments'].values())), advancedToFinalTest=read(BATCH/'validation-assessment.json')['advance'],
                orderStable=queue['shadowPreference'] is not None,
                readerQuestion=read(QUEUE.with_name('manifest.json'))[0]['readerQuestion'])
