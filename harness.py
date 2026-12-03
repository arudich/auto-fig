"""Inspect the current drawer contract and the evidence behind hand edits."""
import argparse
import hashlib
import json
import re
from title_review import RULE as HEADLINE_RULE
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRAMES_REQUEST = re.compile(
    r"(?:^|[.!?]\s+)(?:please\s+)?use (?:the )?(?:auto fig['’]s )?"
    r"(?:(?:data[ -]first|shared[ -]scale) frames|frames (?:API|renderer|operation))\b",
    re.I)
COMPOSITION_REQUEST = re.compile(
    r"(?:^|[.!?]\s+)(?:please\s+)?use (?:the )?(?:auto fig['’]s )?"
    r"(?:compact composition|composition (?:API|renderer|operation))\b",
    re.I)


def plotting_standards():
    return (ROOT / 'drawing-standards.md').read_text().strip()


def editorial_instructions():
    return '\n\n'.join(((ROOT / 'drawing.md').read_text().rstrip(),
                        HEADLINE_RULE, plotting_standards()))


def instructions():
    index, schema = (ROOT / 'drawing-api.md').read_text().split('\n\n', 1)
    return index + '\n\n' + editorial_instructions() + '\n\nDrawing API\n' + schema


def input_context(recent,scene,text,objective=None,*,compact=False):
    data={'recent':recent,'scene':scene,'text':text}
    if objective is not None:
        if not isinstance(objective,str) or not objective.strip() or len(objective)>48000:
            raise ValueError('Expected an original figure question of up to 48000 characters.')
        data['originalObjective']=objective
    if compact:
        data['drawing_mode']='compact'
        return json.dumps(data,ensure_ascii=False)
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
    if not scene and FRAMES_REQUEST.search(text):
        data['drawing_contract']='frames'
    if not scene and COMPOSITION_REQUEST.search(text):
        data['drawing_contract']='composition'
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

REVISION_GUIDE = """When an edit changes how the reader follows the picture, change the body marks, grouping or panel layout where the evidence lives. Preserve the working data and calculation. You may replace entire panels. For a displayed vector you can edit its existing program without re-emitting data arrays: {"op":"editVector","id":"panel-id","edits":[{"find":"exact unique source fragment","put":"replacement JS"}],"headline":"New Headline","title":"","height":600}. Replacements apply in order, together. Copy each anchor exactly. Omit headline, title and height to keep them; an empty title removes the panel subtitle. To change only the headline, title or height, omit edits. Use the existing fig drawing API. If the requested change is just wording, caption is sufficient. Use fig.section(x,y,width,marker,label,color) for a visually distinct heading immediately above existing evidence (y is its center; reserve 30 px). Use fig.arrow([x1,y1],[x2,y2],color) for directed links; the renderer supplies line markers automatically, so omit raw defs and marker definitions. Keep changes local to the scope where their coordinates are defined. If the request changes the body and an obsolete subtitle, remove it in the same validated edit. Stop after the change is complete."""

FRAMES_REVISION = """Revise the existing figure in one JSON command. Preserve its objective, id and everything outside the requested change. For a local edit use {"op":"editFrames","id":"main","set":{"functions":{"f":"2*x"}},"views":{"0":{"note":"New explanation"}}}. set changes shared fields and views maps zero-based view numbers to changes. Named points, functions, and move entries merge; lists replace. Omit every unchanged field. Keep internal function identifiers stable. A shared function change refreshes its curves and measurements. Update literal annotations that quote the old result, and preserve the axes except when the requested data need new limits. For a wording-only edit use caption. For a new composition you may replace the panel with op:"panel" and the same id. End after the closing brace."""

COMPOSITION_REVISION = """Revise the displayed composition in one JSON command. Preserve its objective and keep unrelated evidence. Use {"op":"editComposition","id":"main","set":{"roles":{"input":"blue"}},"blocks":{"result":{"title":"Read the Final Value"}}}. In set, roles and data merge by name. A replacement tone retains the role's legend label. In blocks, fields merge into each named block; null removes a block. To add or remove blocks, update set.rows to list the new arrangement. A replacement kind needs its full block fields. Use shared data or a role change to update its references together. End after the closing brace."""

COMPACT_REVISION = """Use the shortest drawing code that delivers the requested visual change. Keep the original question and any useful evidence. Use a local edit when it can deliver the change. For a redesign, use the compact drawing operations and bind shared data, colors and coordinates once. Compare new labels against the available space and keep captions and marks legible."""

DATA_REPORT_GUIDE = """Use the supplied dataset and field definitions as the source of all marks and numeric claims. In a vector panel read data.dataset. A composition has the dataset in shared data under dataset. To use it in a vector block, set that block's data to {"$ref":"dataset"} and read data directly inside its program. A typed block can refer to an array with {"$ref":"dataset.fieldName"}. The renderer attaches the dataset. Omit the original rows from your response. Compute any filtering and new summaries from the attached values. Retain exact units and distinguish measured data from fitted or derived quantities."""

DATA_PLOT_GUIDE = """Use fig.heatmap for regular grids with a labeled color scale. Use heading lanes and keep callout leaders clear of letters. Use fig.legend with the actual shapes and short meanings when a figure needs a shared key. Repeat symbols with fig.symbol. In matched 3D views use p.scatter with current group indices, p.symbol and p.motion for center marks and moves, and p.triad in a reserved square for axes. Keep the camera, bounds and color roles fixed. State once what the movement arrows cover. Let view headings and the shared chart scale carry the sequence. Keep each bottom caption to one short observation. Pass raw data pairs [x,y] to f.path, f.step and f.guide. Use f.at only for marks drawn in canvas coordinates."""

DATA_READING_GUIDE = """For a two-sided comparison on shared rows, call fig.mirrorBars with the original row labels and both series. For sampled values held between events use f.step and f.stepBand. Use f.guide for dashed references, xLabelGap on axes for spacing, and textBox inside an allotted caption lane.

Before showing outcomes of a transformation, give the common input and the meaning of its reference result in the opening visual. Where the main result depends on the subject or population, name what was measured, who was counted and any material scope the source leaves unspecified. Pair unfamiliar event marks with nearby keys. Give central uncertainty its visible scope and supplied method. Place shared settings with the key in the reader's first view of the comparison. Prefer operational units, give color to the evidence it identifies, and omit technical synonyms or raw lists when the picture already conveys their meaning."""


def compact_turn(scene, data=False):
    kinds = {panel.get('kind') for panel in scene or [] if isinstance(panel,dict)}
    # A figure that already uses typed blocks keeps the contract that describes them.
    contract = composition_instructions() if kinds & {'composition','frames'} else core_instructions(data)
    if not scene:
        return contract
    edits = [COMPACT_REVISION]
    if 'composition' in kinds:
        edits.append(COMPOSITION_REVISION)
    if 'frames' in kinds:
        edits.append(FRAMES_REVISION)
    if 'vector' in kinds:
        edits.append(REVISION_GUIDE)
    edits.append(contract)
    return '\n\n'.join(edits)


def for_turn(prompt):
    try:
        context = json.loads(prompt)
    except ValueError:
        return instructions()
    if isinstance(context,dict) and context.get('drawing_mode')=='compact':
        guide = compact_turn(context.get('scene'), 'dataset' in context)
        return '\n\n'.join((guide,DATA_REPORT_GUIDE,DATA_PLOT_GUIDE,DATA_READING_GUIDE)) if 'dataset' in context else guide
    if isinstance(context,dict) and context.get('scene'):
        if all(isinstance(p,dict) and p.get('kind')=='composition' for p in context['scene']):
            return '\n\n'.join((COMPOSITION_REVISION, plotting_standards(), composition_signature()))+'\n'
        if all(isinstance(p,dict) and p.get('kind')=='frames' for p in context['scene']):
            reference = 'Reference for new marks or a different composition\n'+frames_signature()
            return '\n\n'.join((FRAMES_REVISION, plotting_standards(), reference))+'\n'
        kinds=', '.join(str(p.get('id'))+' ('+str(p.get('kind'))+')' for p in context['scene'] if isinstance(p,dict))
        composition = '\n'+COMPOSITION_REVISION if any(isinstance(p,dict) and p.get('kind')=='composition' for p in context['scene']) else ''
        return instructions() + '\n' + REVISION_GUIDE + composition + '\nDisplayed panels: '+kinds+('. Use editVector only on the listed vector panels.' if any(isinstance(p,dict) and p.get('kind')=='vector' for p in context['scene']) else '. No editable vector program exists here. To construct custom artwork, send a new op:panel of kind:vector with the same id and a complete program.')
    route = context.get('drawing_contract') if isinstance(context, dict) else None
    if route == 'frames':
        return frames_instructions()
    if route == 'composition':
        return composition_instructions()
    if not isinstance(route, str) or route not in ROUTE_KINDS:
        text = context.get('text') if isinstance(context, dict) else None
        guide = '\n\n'+MATCHED_VIEW_GUIDE if isinstance(text,str) and MATCHED_VIEW_REQUEST.search(text) else ''
        return instructions()+guide
    prefixes = tuple(kind + ':' for kind in (*ROUTE_KINDS[route], 'vector'))
    catalog = (ROOT / 'drawing-api.md').read_text().splitlines()
    signatures = [line for line in catalog if line.startswith(prefixes)]
    return (editorial_instructions() + '\n\nAvailable operations for this turn\n'
            + '\n'.join(signatures))


def frames_signature():
    catalog = (ROOT/'drawing-api.md').read_text().splitlines()
    return next(line for line in catalog if line.startswith('frames:'))


def composition_signature():
    catalog = (ROOT/'drawing-api.md').read_text().splitlines()
    return next(line for line in catalog if line.startswith('composition:'))


def frames_instructions():
    catalog=(ROOT/'drawing-api.md').read_text().splitlines()
    capabilities=[line for line in catalog if line.startswith(('frames:','composition:'))]
    return '\n\n'.join(((ROOT/'drawing-frames.md').read_text().rstrip(), plotting_standards(),
                        '\n'.join(capabilities)))+'\n'


def composition_instructions():
    return (ROOT/'drawing-composition.md').read_text().rstrip()+'\n\n'+plotting_standards()+'\n'


def core_instructions(data=False):
    """The contract for new figures: one custom drawing program with a few helpers.

    A turn that reports a supplied dataset also gets the chart helpers its guides name.
    """
    parts = [(ROOT/'drawing-core.md').read_text().rstrip()]
    if data:
        parts.append((ROOT/'drawing-data.md').read_text().rstrip())
    return '\n\n'.join(parts)+'\n\n'+plotting_standards()+'\n'


def revision():
    return hashlib.sha256(instructions().encode() + frames_instructions().encode()
                          + composition_instructions().encode() + core_instructions(True).encode()
                          + Path(__file__).read_bytes()).hexdigest()[:12]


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
    parser.add_argument('--layout', type=Path, help='Show the rendered block bounds of a composition command.')
    args=parser.parse_args()
    if args.layout:
        from composition import composition_summary
        result=composition_summary(json.loads(args.layout.read_bytes()))
    else:
        result=lookup(' '.join(args.query))
    print(json.dumps(result, indent=2, ensure_ascii=False))
