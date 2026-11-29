"""Suggest a single visible improvement from the rendered figure and the reader's question."""
from contextlib import closing
import json
from pathlib import Path
from providers import DEFAULT_MODEL, stream_http

MODEL = 'gpt-6-luna'
MODELS = (MODEL,DEFAULT_MODEL,'gpt-6.1-terra')
RUBRIC = Path(__file__).resolve().parent/'evaluation/refinement/critic.txt'
FIELDS = ('decision','trace','observation','instruction','preserve')
REVIEW_FORMAT = dict(type='json_schema', name='visual_edit_review', strict=True,
                     schema=dict(type='object', additionalProperties=False, required=list(FIELDS),
                                 properties=dict(decision=dict(type='string', enum=['revise','finish']),
                                                 **{field:dict(type='string') for field in FIELDS[1:]})))

DESIGN_BRIEF = """If the reader asks for a revision, first identify the change they want to be able to SEE. Decide what work the current words or marks do, where that work belongs in the revised picture, and what observable difference would satisfy the request. If the request calls for a compositional change, don't settle for another caption. Recommend one coherent design, with the source and destination named. When no specific edit is requested, choose the improvement that most reduces the reader's inference effort, or finish. State one way to check the result in the revised image."""

VISIBLE_EVIDENCE = """Before proposing an edit, inspect the picture for hidden glyphs under later artwork, leaders that touch letters, and unintended background-colored seams between adjacent samples. A blocky raster can still be correct. Check whether a repeated view preserves the same coordinates and shows the changing state of the evidence as well as the moving summary marks. When the data's changing membership or category explains that movement, check whether the individual marks carry the same category encoding as the summary. Check annotation economy: keep labels that identify measurements or explain a relationship, and flag text that only names already-obvious negative space. Name each material defect you can actually point to, then prioritize one coherent repair. A clean panel with visible evidence can be kept."""

def instructions():
    base=RUBRIC.read_text().replace('For this individual image,','Consider one change that could make the central idea easier to discover even if every caption is correct. Respect the reader’s current request when supplied. Compare what the eye can do before and after that change. Name the existing evidence, a specific change to its placement, grouping, geometry or representation if warranted, and what the reader could then see directly. A request to relocate an explanation requires a visible destination for it. Keep an effective figure when no material gain is apparent.\nFor this individual image,')
    return base+'\n'+VISIBLE_EVIDENCE+'\n'+DESIGN_BRIEF

def review(objective, png, focus, record, *, rubric=None, model=MODEL, structured=False):
    if model not in MODELS:raise ValueError('Unknown visual reviewer.')
    contract = instructions() if rubric is None else rubric
    prompt = json.dumps(dict(originalQuestion=objective, readerRequest=focus),ensure_ascii=False)
    record.update(model=model, prompt=prompt, instructions=contract)
    options = {}
    if structured:
        options['text_format'] = record['responseFormat'] = REVIEW_FORMAT
    parts=[]
    try:
        with closing(stream_http('direct',prompt,lambda usage:record.update(usage=usage),model=model,
                                 preview_png=png,instructions_override=contract,output_limit=950,**options)) as stream:
            for part in stream:parts.append(part)
    finally:
        record['raw']=''.join(parts)
    result=json.loads(record['raw'])
    if not isinstance(result,dict) or result.get('decision') not in ('revise','finish') or not all(
        isinstance(result.get(key),str) and result[key].strip() for key in FIELDS[1:]):
        raise ValueError('The reviewer returned an incomplete suggestion.')
    return {key:result[key] for key in FIELDS}
