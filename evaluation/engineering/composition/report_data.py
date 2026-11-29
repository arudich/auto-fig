"""Assemble the evidence for Sol’s visual composition handoff."""
from collections import Counter
from pathlib import Path
import json

from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def study(name):
    return read(HERE/name/'assessment.json')


def comparison(name,label):
    data=study(name)
    arms=data['arms']
    metrics=data['comparison']['metrics']
    return dict(label=label,n=arms['app']['attempts'],
                appTokens=arms['app']['medians']['totalTokens'],
                compactTokens=arms['native']['medians']['totalTokens'],
                tokenReductionPercent=round(-100*metrics['totalTokens']['medianRelative'],1),
                codeReductionPercent=round(-100*metrics['bytes']['medianRelative'],1),
                displayableApp=arms['app']['displayable'],displayableCompact=arms['native']['displayable'],
                clearApp=arms['app']['strict'],clearCompact=arms['native']['strict'],
                firstPanelGainSeconds=round(-metrics['firstSeconds']['medianDifference'],2),
                timedPairs=metrics['firstSeconds']['count'])


def exact_pair(folder, topic, original, candidate, label):
    paths=[HERE/folder/f'{topic}--local--{arm}.json' for arm in (original,candidate)]
    before,after=map(read,paths)
    return dict(label=label,before=before['sourceBytes'],after=after['sourceBytes'],
                reductionPercent=round(100*(1-after['sourceBytes']/before['sourceBytes']),1))


def image(path,key):
    file=HERE/path
    with Image.open(file) as asset:
        width,height=asset.size
    return dict(key=key,path=str(file.relative_to(ROOT)),width=width,height=height)


def report_data():
    stress=read(HERE/'layout-controls-final-release/checks.json')
    history=read(HERE/'historical-final.json')
    spatial=study('spatial-extension')
    cue=study('layout-cue')['arms']
    judges=Counter()
    for path in HERE.glob('story-reader*/*--pair.json'):
        result=read(path)
        choice=result.get('review',{}).get('choice')
        judges[result['order']['AB'.index(choice)] if choice in ('A','B') else choice or 'missing']+=1
    edits=[read(file) for file in (HERE/'revisions').glob('*--sol--*.json')]
    recolor=next(row for row in edits if row['id']=='shared-read-edit')
    direct_gap = study('measurements-vector')
    typed_gap = study('measurements')
    replay = read(HERE/'replay-audit.json')['measurements-vector-clearance']
    examples=[image('spatial-extension/rotated-cylinder-projection--sol--extended.png',
                    'Sol Draws a Tilted Disk')]
    candidates=[
        *examples,
        image('replication/rc-step-charging-balance--sol--native.png','Compact Capacitor Figure'),
        image('replication/rc-step-charging-balance--sol--app.png','Default Capacitor Figure'),
        image('revisions/shared-read-edit--sol--edit.png','One Shared-Value Edit'),
        image('network-controls/network-residual-control--local--graph.png','Native Graph Control'),
        image('measurements-vector-clearance/queue-counts-to-backlog--sol--gap.png','Measured Backlog'),
        image('text-controls/p-norm-unit-balls-diamond-disc-square--local--text-boxes.png','Fitted Unit-Ball Labels'),
    ]
    return dict(
        comparisons=[comparison('production-comparison','First Eight Topics'),comparison('replication','Second Eight Topics')],
        local=dict(controls=stress['controls'],rendered=stress['statuses']['complete'],browser=stress['browserScenes'],
                   browserDefects=len(stress['browserDefects']),archived=history['uniquePanels'],
                   archivedFailures=history['transitions'].get('complete → failed',0)),
        compositionalPlan=dict(tasks=cue['uncued']['attempts'],uncued=cue['uncued']['kinds'].get('composition',0),
                               planFirst=cue['plan-first']['kinds'].get('composition',0),
                               clearUncued=cue['uncued']['strict'],clearPlanFirst=cue['plan-first']['strict']),
        spatial=dict(total=6,spatialTasks=4,cameraUse=sum('space3d' in row.get('vectorTools',[])
                                                       for row in spatial['rows'] if row['arm']=='extended'),
                     oldClear=spatial['arms']['compact']['strict'],newClear=spatial['arms']['extended']['strict']),
        sourceExamples=[
            exact_pair('controls','projection-story','vector','composition','Projection and Residual'),
            exact_pair('controls','sweep-story','vector','composition','Crossing Segments'),
            exact_pair('geometry-controls','surface-flux-decomposition','manual','space3d','Surface Flux'),
            exact_pair('network-controls','network-fill-control','manual','graph','Sparse Elimination Graph'),
        ],
        blind=dict(comparisons=sum(judges.values()),default=judges['app'],compact=judges['native']),
        measurement=dict(typedAppropriate=4, typedUsed=typed_gap['arms']['gap']['gapFigures'],
                         customAppropriate=4, customUsed=direct_gap['arms']['gap']['gapFigures'],
                         live=replay['outcomes']['rendered → rendered'],
                         replayed=replay['n'], attempts=replay['n']),
        edits=dict(passed=sum(bool(row.get('checks')) and all(row['checks'].values()) for row in edits),
                   n=len(edits),recolorBytes=len(recolor['rawOutput'].encode())),
        decision='Keep the full Sol reference. Compact composition is available on request.',
        next='Test visual evidence that carries through multiple blocks on fresh, difficult prompts.',
        timingNote='First server panel time uses prompts where both arms rendered a panel.',
        qualityNote='Clear means engineering review passed fidelity, visible evidence and readability. No new figures have a reader acceptance.',
        examples=examples,candidates=candidates)


def release_data():
    data = study('release-transfer')
    tags = {
        'heap-root-removed-sift-down': 'Heap Deletion',
        'rank-one-amendment-inverse-action': 'Inverse Update',
        'spring-coupling-two-normal-modes': 'Coupled Springs',
        'pooled-rate-reversal-from-weights': 'Pooled Rates',
        'unwrap-phase-at-one-discontinuity': 'Phase Unwrapping',
        'edit-distance-adjacent-transposition': 'Edit Distance',
        'delaunay-flip-moving-corner': 'Delaunay Edge Flip',
        'expected-steps-absorbing-network': 'Expected Exit Time',
    }
    cases = {}
    for row in data['rows']:
        case = cases.setdefault(row['id'], {'label':tags[row['id']]})
        case[row['arm']] = {key:row[key] for key in ('totalTokens','displayable','strict','firstSeconds','status')}
    summary = comparison('release-transfer','Released Library')
    gain = summary['firstPanelGainSeconds']
    summary.update(firstPanelDifferenceSeconds=abs(gain),
                   firstPanelDirection='compact earlier' if gain>0 else 'compact later' if gain<0 else 'same time')
    replay = study('release-transfer-replayed')['arms']
    return dict(cases=list(cases.values()), summary=summary,
                replays=dict(compactRendered=replay['native']['statuses'].get('complete',0),
                             fullRendered=replay['app']['statuses'].get('complete',0)),
                decision='Keep the full Sol reference as the default. Offer compact composition on request.',
                scope='Eight new paired prompts on the same released renderer. Clear figures pass engineering review.')
