"""Predict the reader's glance from the rendered figure: after a look of one to three seconds, does the figure make them want to read it?"""
from contextlib import closing
import json
import re
import time

from providers import MODEL, stream_http
from review_language import with_ste

OUTPUT_LIMIT = 500


def review(png, record, instructions, *, model=MODEL):
    """Return dict(score=1..5, causes=[dict(what, where)]) for one PNG. RECORD receives the exact request, reply, usage and time."""
    contract = with_ste(instructions)
    prompt = 'Give the glance score for this figure.'
    record.update(model=model, prompt=prompt, instructions=contract)
    parts, start = [], time.monotonic()
    try:
        with closing(stream_http('direct', prompt, lambda usage: record.update(usage=usage), model=model, preview_png=png,
                                 instructions_override=contract, output_limit=OUTPUT_LIMIT)) as stream:
            for part in stream:
                parts.append(part)
    finally:
        record.update(raw=''.join(parts), ms=round(1000 * (time.monotonic() - start)))
    found = re.search(r'\{.*\}', record['raw'], re.S)
    result = json.loads(found[0]) if found else None
    if not isinstance(result, dict) or result.get('score') not in (1, 2, 3, 4, 5) or not isinstance(result.get('causes', []), list):
        raise ValueError('The reviewer gave no glance score.')
    causes = [dict(what=str(c.get('what', '')).strip(), where=str(c.get('where', '')).strip()) for c in result.get('causes', []) if isinstance(c, dict)]
    return dict(score=result['score'], causes=[c for c in causes if c['what']][:2])
