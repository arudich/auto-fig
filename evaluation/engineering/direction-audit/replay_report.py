"""Refit the text and crop bounds to Sol's unchanged report template without inference."""
from assess import assess,HERE,ROOT
import base64,json
from trial import measure
from export_trial import export
out=ROOT/'evaluation/report/authors'
source=out/'direction-audit-1.json'
original=json.loads(source.read_bytes())
data=assess()
(HERE/'assessment.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
report={k:original[k] for k in ('model','purpose','instructionsSha256','instructions','rawOutput')}
report.update(mode='offline',source=source.name,prompt=dict(original['prompt'],data=data),commands=[],
              figureImages={e['key']:base64.b64encode((ROOT/e['path']).read_bytes()).decode() for e in data['examples']})
dest=out/'direction-audit-2.json'
measure([report['rawOutput']],report,vector_data=data)
assert report['commands'][0]['program']==original['commands'][0]['program']
export(report,dest.with_suffix('.png'))
dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
