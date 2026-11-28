"""Replay the actual Sol-advised Luna stream after recognizing already-applied edits."""
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from evaluation.refinement.chains import scene_after
from trial import measure
from export_trial import export
source=ROOT/'evaluation/refinement/runs/pulse--structural-sol-review/draw-attempt-1.json'
live=json.loads(source.read_bytes())
parent=live['context']['scene']
record=dict(mode='offline',id='pulse',source=source.name,sourceBatch='../refinement/runs/'+source.parent.name,commands=[])
measure([live['raw']],record,scene=parent)
record['sceneAfter']=scene_after(parent,record['commands'])
assert record['sceneAfter'][0]['program']==live['sceneAfter'][0]['program']
dest=HERE/'pulse--luna--replay.json'
export({'commands':record['sceneAfter']},dest.with_suffix('.png'))
dest.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
