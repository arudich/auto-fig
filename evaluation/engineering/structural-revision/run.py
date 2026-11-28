"""Bounded paired reviewer-to-drawer pilot on identical archived parents."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from evaluation.refinement.chains import attempt,scene_after,deadline
from export_trial import export
import harness
from providers import stream_http
from trial import measure
import visual_review

def run(case,arm,drawer=visual_review.MODEL):
    room=json.loads((ROOT/'evaluation/human/reader-rooms'/(case['room']+'.json')).read_bytes())
    parent=next(r for r in room['revisions'] if r['id']==case['revision'])
    img=Path('evaluation/human/reader-rooms/images')/(parent['sha']+'.png')
    png=(ROOT/img).read_bytes()
    assert hashlib.sha256(png).hexdigest()==parent['sha']
    objective=room.get('originalObjective',room['prompt'])
    focus=next((r['value'] for r in room['feedback'] if r['id']==case.get('focusEvent')),'')
    folder=ROOT/'evaluation/refinement/runs'/(case['id']+'--structural-'+arm)
    folder.mkdir(exist_ok=True)
    rubric=visual_review.instructions() if arm!='prior' else subprocess.check_output(
          ['git','show','2d392f6:evaluation/refinement/critic.txt'],cwd=ROOT,text=True)
    reviewer='gpt-6.2-sol' if arm=='sol-review' else visual_review.MODEL
    def inspect(rec,path):
        rec['review']=visual_review.review(objective,png,focus,rec,rubric=rubric,model=reviewer)
    _,critic=attempt(folder,'critic',dict(phase='critic',model=reviewer,image=str(img),imageSha256=parent['sha']),inspect,False)
    if critic['status']!='complete' or critic['review']['decision']=='finish':return
    review=critic['review']
    text='\n'.join(filter(None,[focus,review['observation'],review['instruction'],'Preserve: '+review['preserve']]))
    context=harness.input_context([],parent['scene'],text,objective)
    contract=harness.instructions() if arm=='prior' else harness.for_turn(context)
    def draw(rec,path):
        raw=[]
        try:
            with deadline(120),closing(stream_http('direct',context,lambda u:rec.update(usage=u),model=drawer,
                        preview_png=png,instructions_override=contract)) as chunks:
                def stream():
                    for chunk in chunks:raw.append(chunk);yield chunk
                measure(stream(),rec,scene=parent['scene'])
        finally:
            rec['raw']=''.join(raw)
            rec['sceneAfter']=scene_after(parent['scene'],rec['commands'])
            if rec['sceneAfter']!=parent['scene']:
                export({'commands':rec['sceneAfter']},path.with_suffix('.png'))
        if rec['sceneAfter']==parent['scene']:raise ValueError('No changed figure.')
    draw_folder=folder if drawer==visual_review.MODEL else folder.with_name(folder.name+'-sol')
    draw_folder.mkdir(exist_ok=True)
    attempt(draw_folder,'draw',dict(id=case['id'],condition='structural '+arm,model=drawer,criticRecord=str((folder/'critic-attempt-1.json').relative_to(ROOT)),
            context=json.loads(context),instructions=contract,commands=[],parentSha256=parent['sha']),draw,False)

if __name__=='__main__':
    cases=json.loads((HERE/'plan.json').read_bytes())['cases']
    if sys.argv[1:]==['--sol-review']:
        run(cases[0],'sol-review');sys.exit()
    if sys.argv[1:]==['--followup']:
        for case in cases:run(case,'design')
        run(cases[0],'design','gpt-6.2-sol')
        sys.exit()
    for case in cases:
        for arm in (('prior','candidate') if case==cases[0] else ('candidate','prior')):run(case,arm)
