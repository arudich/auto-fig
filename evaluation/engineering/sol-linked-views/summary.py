"""Summarize recorded draw, critique and local replay outcomes for the report."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads((ROOT/path).read_text())


def local(name):
    return (HERE/name).relative_to(ROOT)


def facts(run):
    data = read(run)
    program = '\n'.join(c.get('program','') for c in data['commands'])
    layout = data.get('layout',{}).get('panels',[])
    return dict(firstSeconds=round(data['firstRenderedPanelMs']/1000,1) if data.get('firstRenderedPanelMs') is not None else None,
                status='export failed' if data.get('exportError') else data['status'],
                outputTokens=data.get('usage',{}).get('output_tokens'),
                usesHelpers=any(name in program for name in ('fig.compare(', 'fig.probe(')),
                collisions=sum(len(p['clipped'])+p['overlapCount'] for p in layout),
                error=data.get('error') or data.get('exportError'))


def summary():
    grades = read(local('masked-grades.json'))
    key = read(local('grading-key.json'))
    live = []
    for name in sorted(grades):
        path = Path(key[name])
        topic, _, arm = path.stem.split('--')
        live.append(dict(topic=topic, arm=arm, **grades[name], **facts(path.with_suffix('.json'))))
    replays = []
    for topic in ('phase-portrait','toposort'):
        replay = read(local(f'{topic}--local--linked-render.json'))
        before, after = replay['sourceProgramChars'], replay['programChars']
        replays.append(dict(topic=topic, before=before, after=after, lessPercent=round(100*(before-after)/before),
                            image=str(local(f'{topic}--local--linked-render.png'))))
    critics = []
    for topic in ('sampling-jitter','fft'):
        for arm in ('baseline','candidate'):
            path = Path('evaluation/refinement/runs')/f'{topic}--sol-design'/f'visual-review-{arm}.json'
            record = read(path)
            critics.append(dict(topic=topic, arm=arm, status=record['status'],
                                instruction=record.get('review',{}).get('instruction'),
                                error=record.get('error')))
    schema_smoke = read(Path('evaluation/refinement/runs/fft--sol-design/visual-review-baseline-schema.json'))
    helper_card = [dict(arm=arm, **facts(local(f'inverse-kinematics--sol--{arm}.json')))
                   for arm in ('full-catalog','helper-card')]
    return dict(default='One Sol draw. Visual review and headline checks are on demand.',
                live=live, replays=replays, critics=critics, schemaSmoke=schema_smoke['status'],
                helperCard=helper_card,
                helperCardResult='Both inverse-kinematics draws used overlaid arms and circle intersections. Neither used the new helpers. The example is unproven.',
                liveResult='Both arms showed the requested evidence twice. The linked-views arm was slower on both topics, used neither helper and introduced an overlapping spring label.',
                replayResult='The probe moved the phase labels away from the axis. Paired viewports reused the graph layout. Both local replays passed the label check.',
                reviewerResult='The original timing reviewer proposed a visible geometry change. The ambitious brief asked for a title edit. Its FFT answer failed JSON parsing, and the structured-output smoke test returned a valid review.',
                decision='Keep the helpers and structured reviewer outputs. Keep the existing drawing and review briefs.',
                nextExperiment='Test shorter helper examples across different unseen figure types before adopting them.',
                candidates=[
                    dict(key='Spring Before', path=str(local('phase-portrait--sol--baseline.png'))),
                    dict(key='Spring With Point Probes', path=replays[0]['image']),
                    dict(key='Build Graph With Matched Views', path=replays[1]['image']),
                ])


if __name__ == '__main__':
    print(json.dumps(summary(),ensure_ascii=False,indent=2))
