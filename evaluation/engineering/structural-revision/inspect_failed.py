"""Inspect Luna's proposed L-BFGS redesign using the renderer's native line arrowheads."""
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from trial import measure
from export_trial import export
source=ROOT/'evaluation/refinement/runs/lbfgs--structural-candidate/draw-attempt-1.json'
live=json.loads(source.read_bytes())
command,end=json.JSONDecoder().raw_decode(live['raw'].strip())
# This archived program declares no arrowhead artwork. The renderer already supplies
# the referenced marker for each line. Keep the calculation, text and layout intact.
declaration="draw('defs',{}); draw('marker',{id:'a',viewBox:'0 0 10 10',refX:8,refY:5,markerWidth:7,markerHeight:7,orient:'auto-start-reverse'},'');"
assert command['program'].count(declaration)==1 and "'marker-end':'url(#a)'" in command['program']
command['program']=command['program'].replace(declaration,'')
record=dict(mode='offline',id='lbfgs',source=source.name,sourceBatch='../refinement/runs/'+source.parent.name,commands=[],
            localChange='Removed empty defs and marker declarations. The renderer supplies the line arrowheads. Replayed the first complete panel command.')
measure([json.dumps(command)],record,scene=live['context']['scene'])
dest=HERE/'lbfgs--luna--inspection.json'
export(record,dest.with_suffix('.png'))
dest.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
