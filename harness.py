"""Inspect the current drawer contract and the evidence behind hand edits."""
import argparse
import hashlib
import json
import re
from title_review import RULE as HEADLINE_RULE
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def instructions():
    index, schema = (ROOT / 'drawing-api.md').read_text().split('\n\n', 1)
    return index + '\n\n' + (ROOT / 'drawing.md').read_text() + '\n'+HEADLINE_RULE+'\nDrawing API\n' + schema


def input_context(recent,scene,text,objective=None):
    data={'recent':recent,'scene':scene,'text':text}
    if objective is not None:
        if not isinstance(objective,str) or not objective.strip() or len(objective)>48000:
            raise ValueError('Expected an original figure question of up to 48000 characters.')
        data['originalObjective']=objective
    # Retrieve by the requested operation. Ongoing edits retain the full command set.
    has_points=re.search(r"\bpoints?\b",text,re.I)
    window_search=re.search(r"\b(search|query|selection) (box|window|region)|\brange (search|query)",text,re.I)
    has_order_code=re.search(r'permutations?|orders? to name|order(?:s|ing)? the (?:other|remaining)|slot orders',text,re.I)
    message_task=re.search(r'\b(message|encode|decode|code|secret|hidden|pocket)\w*\b',text,re.I)
    ring = re.search(r'consistent hash|(?:shard|hash|token|server|storage) ring|ring of (?:nodes|servers)', text, re.I)
    event = re.search(r'join|leav|remov|disappear|fail|add|insert|depart', text, re.I)
    if not scene and ring and event and not re.search(r'counter.?clockwise|anti.?clockwise|predecessor|virtual nodes?|replica',text,re.I):
        data['drawing_contract'] = 'successor'
    exchange = re.search(r'diffus|exchang|spread|conduct|laplacian', text, re.I)
    network = re.search(r'graph|network|cluster|triangle|neighbou?r|chambers?|reservoirs?', text, re.I)
    substance = re.search(r'heat|thermal|dye|temperature|concentration', text, re.I)
    if not scene and exchange and network and substance and not re.search(r'one.way|directed|unequal|source term|nonlinear|advection',text,re.I):
        data['drawing_contract'] = 'diffusion'
    if not scene and re.search(r'path (?:compress|halv|splitt)|compress(?:ing|ed)? (?:the )?parent',text,re.I):
        data['drawing_contract'] = 'parent-walk'
    if not scene and has_order_code and message_task:
        data['drawing_contract']='permutation'
    if not scene and re.search(r"binary search|bisect(?:ion)? search",text,re.I):
        data['drawing_contract']='interval'
    if not scene and has_points and window_search:
        data['drawing_contract']='spatial-first'
    return json.dumps(data,ensure_ascii=False)


# Retrieval narrows the API reference. Every route receives the same editorial brief.
ROUTE_KINDS = {
    'successor': ('successor',), 'diffusion': ('diffusion',), 'parent-walk': ('parent-walk',),
    'interval': ('elimination', 'strips'), 'permutation': ('strips', 'codebook', 'cycle'),
    'spatial-first': ('spatial', 'layers3d', 'tree'),
}

MATCHED_VIEW_REQUEST = re.compile(
    r'\b(?:side[ -]by[ -]side|same (?:scale|axes|coordinates)|matched views|separate examples)\b', re.I)
MATCHED_VIEW_GUIDE = """For a matched comparison, the direct layout is a vector panel with top-level views:[{label:"Before",...},{label:"After",...}]. Supply one program that paints a single local view using view, w and h. The renderer handles each title, position and bounds. Keep shared data in data and map it with the same limits across views. Use the regular vector program if your figure needs different compositions."""

REVISION_GUIDE = """When an edit changes how the reader follows the picture, change the body marks, grouping or panel layout where the evidence lives. Preserve the working data and calculation. You may replace entire panels. For a displayed vector you can edit its existing program without re-emitting data arrays: {"op":"editVector","id":"panel-id","edits":[{"find":"exact unique source fragment","put":"replacement JS"}],"title":"","height":600}. Replacements apply in order, together. Copy each anchor exactly. Omit title and height to keep them; an empty title removes the panel subtitle. Use the existing fig drawing API. If the requested change is just wording, caption is sufficient. Use fig.section(x,y,width,marker,label,color) for a visually distinct heading immediately above existing evidence (y is its center; reserve 30 px). Use fig.arrow([x1,y1],[x2,y2],color) for directed links; the renderer supplies line markers automatically, so omit raw defs and marker definitions. Keep changes local to the scope where their coordinates are defined. If the request changes the body and an obsolete subtitle, remove it in the same validated edit. Stop after the change is complete."""

def for_turn(prompt):
    try:
        context = json.loads(prompt)
    except ValueError:
        return instructions()
    if isinstance(context,dict) and context.get('scene'):
        kinds=', '.join(str(p.get('id'))+' ('+str(p.get('kind'))+')' for p in context['scene'] if isinstance(p,dict))
        return instructions() + '\n' + REVISION_GUIDE + '\nDisplayed panels: '+kinds+('. Use editVector only on the listed vector panels.' if any(isinstance(p,dict) and p.get('kind')=='vector' for p in context['scene']) else '. No editable vector program exists here. To construct custom artwork, send a new op:panel of kind:vector with the same id and a complete program.')
    route = context.get('drawing_contract') if isinstance(context, dict) else None
    if not isinstance(route, str) or route not in ROUTE_KINDS:
        text = context.get('text') if isinstance(context, dict) else None
        guide = '\n\n'+MATCHED_VIEW_GUIDE if isinstance(text,str) and MATCHED_VIEW_REQUEST.search(text) else ''
        return instructions()+guide
    prefixes = tuple(kind + ':' for kind in (*ROUTE_KINDS[route], 'vector'))
    catalog = (ROOT / 'drawing-api.md').read_text().splitlines()
    signatures = [line for line in catalog if line.startswith(prefixes)]
    return ((ROOT / 'drawing.md').read_text() + '\n'+HEADLINE_RULE+'\nAvailable operations for this turn\n'
            + '\n'.join(signatures))


def revision():
    return hashlib.sha256(instructions().encode() + Path(__file__).read_bytes()).hexdigest()[:12]


def lookup(query=''):
    """All query terms must occur in the record. An empty query returns the catalog."""
    terms = re.findall(r'\w+', query.casefold())
    records = json.loads((ROOT / 'harness-memory.json').read_text())
    contract = (ROOT / 'drawing-api.md').read_text().rstrip() + '\n' + (ROOT / 'experimental-api.md').read_text()
    capabilities = dict(re.findall(r'^([\w-]+): (.*?)(?=^[\w-]+: |\Z)', contract, re.M | re.S))
    def matches(value):
        content = json.dumps(value, ensure_ascii=False).casefold()
        return all(term in content for term in terms)
    return {'revision': revision(), 'capabilities': {k:v.strip() for k,v in capabilities.items() if matches([k,v])},
            'memory': [record for record in records if matches(record)]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='*')
    print(json.dumps(lookup(' '.join(parser.parse_args().query)), indent=2, ensure_ascii=False))
