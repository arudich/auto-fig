"""Apply a reviewer's scoped field revisions to a saved single-panel model draft."""
import copy
import json
import hashlib
import time

from figures import render
from harness import input_context, for_turn
from providers import stream_http


def edit(previous, fields, feedback, report):
    commands = copy.deepcopy(previous['commands'])
    if not commands and previous.get('rawOutput'):
        commands = [json.loads(previous['rawOutput'])]
    if len(commands)!=1:
        raise ValueError('Scoped editing expects one panel.')
    panel = commands[0]
    allowed = set(panel)-{'id','op','kind'}
    if not fields or set(fields)-allowed:
        raise ValueError('Review fields must already exist on the panel.')
    request=json.loads(input_context([],[],report['passage']))
    request.update({'previousDrawing':panel,'review':feedback,
             'instruction':'Return only replacement values for the listed fields as one JSON object.',
             'fields':fields})
    prompt=json.dumps(request,ensure_ascii=False)
    contract=for_turn(prompt)+'\nReview mode: the existing panel is locked except for the fields requested. Return exactly one JSON object with only those fields as keys. Omit the drawing envelope and all locked fields.'
    report['contractSha256']=hashlib.sha256(contract.encode()).hexdigest()
    # Merge only the unlocked fields even if an editor repeats other data.
    start=time.perf_counter()
    result=''
    for piece in stream_http('direct',prompt,
                             lambda usage:report.update(usage=usage),model=report['model'],instructions_override=contract,output_limit=2400):
        if piece and not result:
            report['firstTextMs']=round((time.perf_counter()-start)*1000)
        result+=piece
    proposed=json.loads(result)
    if not isinstance(proposed,dict) or any(k not in proposed for k in fields):
        raise ValueError('Missing a requested field in the revised panel.')
    panel.update({k:proposed[k] for k in fields})
    render(panel)
    report.update(commands=commands,totalMs=round((time.perf_counter()-start)*1000),
                  firstRenderedPanelMs=round((time.perf_counter()-start)*1000),editedFields=fields)
