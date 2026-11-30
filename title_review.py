"""Independent, text-only editorial check for the visible figure headline."""
from contextlib import closing
import json
from pathlib import Path
from review_language import with_ste

ROOT=Path(__file__).resolve().parent
RULE=("Title the lesson the reader came to learn. For an explanatory request, name the subject and the idea or "
      "mechanism that transfers to another example. Imagine replacing the example while preserving the lesson. "
      "If the headline would become false because it reports the example’s answer, move that result beside its "
      "visual evidence and retitle the figure. Mathematical constants, dimensions or counts that define the idea "
      "belong in a title. When the user asks for the outcome of particular data, a finding about those data belongs there too.")
BASE="Judge the headline as an editor of a standalone engineering figure. Does it serve the original request?"
OUTPUT=(' Return only JSON with verdict ("pass" or "revise"), reason (one concrete sentence about the actual '
        'headline and request), and replacement (a concise Title Case headline if revise, otherwise an empty string).')
MODEL='gpt-6-luna'


def headline(scene,fallback):
    return next((p['headline'] for p in scene if p.get('headline')),None) or (scene[0].get('title') if len(scene)==1 else None) or fallback


def review(objective,title,record,*,rule=True,model=MODEL):
    from providers import stream_http
    prompt=json.dumps(dict(readerQuestion=objective,displayedHeadline=title),ensure_ascii=False)
    instructions=with_ste(BASE+(' '+RULE if rule else '')+OUTPUT)
    record.update(prompt=prompt,instructions=instructions,model=model)
    parts=[]
    try:
        with closing(stream_http('direct',prompt,lambda u:record.update(usage=u),model=model,instructions_override=instructions,output_limit=450)) as chunks:
            for part in chunks: parts.append(part)
    finally:
        record['raw']=''.join(parts)
    parsed=json.loads(record['raw'])
    if (parsed.get('verdict') not in ('pass','revise') or not isinstance(parsed.get('reason'),str) or not parsed['reason'].strip()
            or not isinstance(parsed.get('replacement'),str) or (parsed['verdict']=='revise')!=bool(parsed['replacement'].strip())):
        raise ValueError('Incomplete headline review.')
    return parsed
