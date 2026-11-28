"""Compare independent slide-readiness readings of the same full images."""
from contextlib import closing
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT/'evaluation/refinement'))
from chains import MODELS, attempt, digest, stream_http

BASE = 'Read this standalone engineering figure. Identify its main claim. Decide whether a mathematically literate reader can understand the mechanism and evidence clearly enough to use it as a slide.'
TRACE = (' Before deciding, try to reproduce one consequential inference from the visible marks. Name the input, '
         'the operation or comparison, and the resulting visible change. Check whether you had to invent a value, '
         'supply an absent step, or guess which label goes with a mark. Equations, numbers and extra panels are optional. '
         'An obvious relationship that the picture demonstrates directly is sufficient. Credit it when it works.')
OUTPUT = ' Return only JSON with verdict ("ready" or "revise") and observation (exact visible evidence and decisive reason).'


def main():
    plan = json.loads((HERE/'plan.json').read_text())
    for i, case in enumerate(plan['cases']):
        source = ROOT/case['image']
        if digest(source)!=case['sha256']:
            raise ValueError('The registered reviewer image changed.')
        for arm in (('ordinary','trace') if i%2==0 else ('trace','ordinary')):
            folder = ROOT/'evaluation/refinement/runs'/(case['id']+'--single-read-'+arm)
            folder.mkdir(exist_ok=True)
            rubric = BASE + (TRACE if arm=='trace' else '') + OUTPUT
            def perform(rec, path):
                with closing(stream_http('direct','Read this figure.',lambda u:rec.update(usage=u),
                             model=rec['model'],instructions_override=rubric,
                             preview_png=source.read_bytes(),output_limit=700)) as stream:
                    parts=[]
                    try:
                        for delta in stream: parts.append(delta)
                    finally:
                        rec['raw']=''.join(parts)
                answer=json.loads(rec['raw'])
                if answer.get('verdict') not in ('ready','revise') or not isinstance(answer.get('observation'),str) or not answer['observation'].strip():
                    raise ValueError('Incomplete standalone verdict.')
                rec['review']=answer
            attempt(folder,'critic',dict(phase='critic',model=MODELS['luna'],instructions=rubric,
                    prompt='Read this figure.',image=case['image'],imageSha256=digest(source)),perform,False)

if __name__=='__main__':
    main()
