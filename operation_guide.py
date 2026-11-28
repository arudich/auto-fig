"""Short first-turn capability lists selected by operations in the transcript."""
import re
from pathlib import Path
from title_review import RULE as HEADLINE_RULE

ROOT=Path(__file__).resolve().parent


def shortlist(text):
    def has(pattern):
        return re.search(pattern,text,re.I) is not None
    if has(r'\b(?:moving|rolling) (?:average|mean)\b|\bmatched filter(?:ing)?\b|\bsliding (?:inner|dot) product\b'):
        return ('window-product','plot','vector')
    if has(r'\bl[ -]?bfgs\b|limited.memory bfgs') and has(r'gradient|secant|curvature|inverse.hessian'):
        return ('curvature','vector')
    if has(r'sampl|timing error|jitter|observations?') and has(r'signal|sine|sinusoid|wave|amplitude|ramp|periodic'):
        return ('sampled','plot','vector')
    if has(r'pointer|parent|refere?nce|physical frame|shared object|memory page') and has(r'chang|writ|before|after|chain|replac|privat|compress|rewir|redirect'):
        return ('links','tree','vector')
    return ()


def focused(text):
    names=shortlist(text)
    if not names:
        return None
    api=(ROOT/'drawing-api.md').read_text().splitlines()
    schema={line.partition(':')[0]:line for line in api if ': ' in line}
    return (HEADLINE_RULE+'\nDraw a self-contained worked example. Put the reader’s task first. Make the cause and its consequence '
            'visually checkable. Derive claims and labels from the same example. Give sufficient evidence in the '
            'first panel; stop once it answers the question. Send one complete JSON object per panel. Example '
            'envelope: {"op":"panel","id":"main","kind":"…","headline":"Subject","title":"Reader task"}. '
            'Include the payload fields directly in this object. Optional key explains units or assumptions. '
            'Use the first operation below when its calculation fits. For custom geometry use vector.\n'
            +'\n'.join(schema[name] for name in names))


def payload_contract(text):
    names=shortlist(text)
    if not names:
        return None
    op=names[0]
    schema=next(line for line in (ROOT/'drawing-api.md').read_text().splitlines() if line.startswith(op+':'))
    vector=next(line for line in (ROOT/'drawing-api.md').read_text().splitlines() if line.startswith('vector:'))
    return (HEADLINE_RULE+f'\nYou are filling the data for a {op} figure. The renderer owns the layout and calculations. '
            'Return one JSON object with a short headline naming the subject, a title giving the reader a task, '
            'and the data fields in this signature. The system supplies op, kind and id. A key may define units or '
            'the takeaway in a short phrase. Put the evidence in the data so the reader can see the mechanism. '
            'For a comparison use both states or both observations. Keep the example small and concrete. '
            'Derive any verbal claim from the same inputs. End after the closing brace.\n'+schema+
            '\nOnly if the computed operation cannot convey the mechanism, specify kind:"vector" instead. '+vector)
