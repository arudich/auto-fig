"""Try one evidence-guided edit on a development figure with a verified layout measurement."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'evaluation/engineering')]
from evaluation.learning.coverage import assigned_stage, read
from export_trial import export
from harness import for_turn, input_context
from pilot import MODELS, deadline
from providers import stream_http
from trial import measure
from evaluation.refinement.chains import scene_after

GUIDE = ('Refine the existing drawing to answer the same original question. Inspect the supplied PNG. '
         'The compositor measured these potentially clipped labels and intersecting text boxes in panel coordinates. '
         'Verify the reported obstacles visually, then repair the layout while preserving the mathematical evidence, '
         'sample values, and working parts. The detector cannot see text crossing curves or arrows. '
         'Keep every label comfortably inside its panel and legible.')

def repair(source, measurement, out):
    original, scan = read(source), read(measurement)
    if assigned_stage(original) != 'development':
        raise ValueError('Use a development example for a repair experiment.')
    image = source.with_suffix('.png').read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    if scan.get('sourcePngSha256') != digest or scan.get('replayedPngSha256') != digest:
        raise ValueError('Layout measurement and original pixels must match.')
    flags = [row for row in scan['layout']['panels'] if row['clipped'] or row['overlapCount']]
    if not flags:
        raise ValueError('No measured text defect.')
    instruction = GUIDE + '\n' + json.dumps(flags,ensure_ascii=False)
    edit(source, out, instruction, 'measured edit', dict(measurement=str(measurement.relative_to(ROOT))))


def edit(source, out, instruction, condition, evidence):
    original = read(source)
    image = source.with_suffix('.png').read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    scene = scene_after([],original.get('sceneAfter', original['commands']))
    objective = original.get('originalObjective') or original['prompt']
    context = input_context([],scene,instruction,objective)
    contract = for_turn(context)
    result = dict(id=original['id'],phase='drawer',condition=condition,model=MODELS['luna'],
                  prompt=instruction,originalObjective=objective,context=json.loads(context),instructions=contract,
                  sourceRecord=str(source.relative_to(ROOT)),parentSha256=digest,**evidence,
                  commands=[],status='running')
    with out.open('x') as f:
        json.dump(result,f)
    start = time.monotonic()
    received = []
    try:
        with deadline(95), closing(stream_http('direct',context,lambda u:result.update(usage=u),model=result['model'],
                                              instructions_override=contract,preview_png=image)) as stream:
            def chunks():
                for delta in stream:
                    received.append(delta)
                    yield delta
            measure(chunks(),result,scene=scene)
        result['sceneAfter'] = scene_after(scene,result['commands'])
        export({'commands':result['sceneAfter']},out.with_suffix('.png'),layout=result.setdefault('layout',{}))
        result['status'] = 'complete'
    except Exception as exc:
        result.update(status='failed',error=str(exc))
    result.update(rawOutput=''.join(received),elapsedMs=round((time.monotonic()-start)*1000))
    tmp=out.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    tmp.replace(out)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','measurement','out'):
        p.add_argument(arg,type=Path)
    args=p.parse_args()
    repair(args.source.resolve(),args.measurement.resolve(),args.out.resolve())
