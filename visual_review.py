"""Suggest a single visible improvement from the rendered figure and the reader's question."""
from contextlib import closing
import json
from pathlib import Path
from providers import stream_http

MODEL = 'gpt-6-luna'
MODELS = (MODEL,'gpt-6.2-sol','gpt-6.1-terra')
RUBRIC = Path(__file__).resolve().parent/'evaluation/refinement/critic.txt'

DESIGN_BRIEF = """If the reader asks for a revision, first identify the change they want to be able to SEE. Decide what work the current words or marks do, where that work belongs in the revised picture, and what observable difference would satisfy the request. If the request calls for a compositional change, don't settle for another caption. Recommend one coherent design, with the source and destination named. When no specific edit is requested, choose the improvement that most reduces the reader's inference effort, or finish. State one way to check the result in the revised image."""

def instructions():
    base=RUBRIC.read_text().replace('For this individual image,','Consider one change that could make the central idea easier to discover even if every caption is correct. Respect the reader’s current request when supplied. Compare what the eye can do before and after that change. Name the existing evidence, a specific change to its placement, grouping, geometry or representation if warranted, and what the reader could then see directly. A request to relocate an explanation requires a visible destination for it. Keep an effective figure when no material gain is apparent.\nFor this individual image,')
    return base+'\n'+DESIGN_BRIEF

def review(objective, png, focus, record, *, rubric=None, model=MODEL):
    if model not in MODELS:raise ValueError('Unknown visual reviewer.')
    contract = instructions() if rubric is None else rubric
    prompt = json.dumps(dict(originalQuestion=objective, readerRequest=focus),ensure_ascii=False)
    record.update(model=model, prompt=prompt, instructions=contract)
    parts=[]
    try:
        with closing(stream_http('direct',prompt,lambda usage:record.update(usage=usage),model=model,
                                 preview_png=png,instructions_override=contract,output_limit=950)) as stream:
            for part in stream:parts.append(part)
    finally:
        record['raw']=''.join(parts)
    result=json.loads(record['raw'])
    if not isinstance(result,dict) or result.get('decision') not in ('revise','finish') or not all(
        isinstance(result.get(key),str) and result[key].strip() for key in ('observation','instruction','preserve','trace')):
        raise ValueError('The reviewer returned an incomplete suggestion.')
    return {key:result[key] for key in ('decision','trace','observation','instruction','preserve')}
