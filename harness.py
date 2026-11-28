"""Inspect the current drawer contract and the evidence behind hand edits."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def instructions():
    index, schema = (ROOT / 'drawing-api.md').read_text().split('\n\n', 1)
    return index + '\n\n' + (ROOT / 'drawing.md').read_text() + '\nDrawing API\n' + schema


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


def for_turn(prompt):
    try:
        context=json.loads(prompt)
    except ValueError:
        return instructions()
    if isinstance(context, dict) and context.get('drawing_contract') in ('successor','diffusion','parent-walk'):
        api = (ROOT/'drawing-api.md').read_text().splitlines()
        kind = context['drawing_contract']
        signature = next(line for line in api if line.startswith(kind+':'))
        example = ('When explaining connectivity, encode its control directly: rate is ONE shared scalar and edges are '
                   'pairs of endpoints. Change where heat can travel. Use individual edge rates only to '
                   'represent requested variation. For free starts use a localized pulse.' if kind=='diffusion'
                   else 'Keep any stated initial conditions exactly.')
        structural = kind=='diffusion' and re.search(
            r'\b(topology|shape|connectivity)\b|\b(equal|identical|uniform) (link |edge )?(weights?|rates?)\b',
            context.get('text',''),re.I)
        if structural and not re.search(r'heterogeneous|different rates|variable rates',context['text'],re.I):
            example = ('Use a single rate for every link when isolating structure. An endpoint pair has exactly '
                       'two node names. A bridge with fewer available routes can still have ordinary conductance. '
                       'Retain any explicitly requested distinct coefficients when comparing cases.')
        fields = ('size, nodes, join OR leave, keys' if kind=='successor' else
                  'parents, find, mode' if kind=='parent-walk' else
                  'edges, shared rate (unless rates vary), dt, unit, quantity, initial OR pulse, optional focus, optional groups')
        return (f'Your job is to supply the DATA for a {kind} figure. Output one JSON object. '
                f'Start with "op":"panel","kind":"{kind}","id":"main", then the actual data fields: '
                +fields+'. End with a short subject in headline and a title of at most 8 words. '
                'Use Title Case for both headings, preserving symbols. The renderer draws and explains the result from your inputs. Put any separate insight in key '
                '(at most one short sentence). Do not work out the result in the title. '
                'Preserve every stated input. '+example+'\n'+signature+
                '\nFor other mechanisms use kind vector, height, and a JavaScript program drawing static '
                'SVG via draw(tag,attrs,text). Canvas width 1000.')
    if isinstance(context, dict) and context.get('drawing_contract')=='interval':
        api='\n'.join(line for line in (ROOT/'drawing-api.md').read_text().splitlines() if line.startswith(('elimination:', 'strips:', 'vector:')))
        return ((ROOT/'drawing.md').read_text()+'\nThe elimination panel computes the surviving interval and comparison cost from supplied probes. Use it when those quantities explain the decision. Strips can align other discrete states. '+api)
    if isinstance(context, dict) and context.get('drawing_contract')=='permutation':
        api=(ROOT/'drawing-api.md').read_text().splitlines()
        subset='\n'.join(line for line in api if line.startswith(('strips:', 'codebook:', 'cycle:', 'vector:')))
        return ((ROOT/'drawing.md').read_text()+"\nA codebook computes a worked mechanism from both participants’ perspectives. Compose the evidence around the choice that makes the message decodable. Codebook fields: "
                ' "op":"panel","id":"message","kind":"codebook","headline","title","tokens","choices","send","setup". '
                "There is no preselected secret unless the input explicitly specifies one. Work the selection rule forward "
                "from the actual input. Tokens are only the symbols that can be rearranged, in the agreed priority order. "
                "Use prefix for a fixed first slot OR leads for a restricted choice of first symbol. "
                "Show the starting set, general branches and the selected example in setup rows. The renderer then "
                "shows both participants using one computed permutation. No setup row should state a permutation, receiver answer or candidate number; those are computed. If a proof is requested give the actual "
                "general bound in proof rows, distinct from the example. Each value is one brief token, "
                "not a sentence. For cyclic encoding supply ring with the whole cycle and skip visible symbols. Omit choices when ring is present. For a requested wrap, count past the final element into the beginning. Short Title Case headings. Omit key unless a symbol needs a legend.\n"+subset)
    if not isinstance(context,dict) or context.get('drawing_contract')!='spatial-first':
        return instructions()
    api=(ROOT/'drawing-api.md').read_text().splitlines()
    capabilities='\n'.join(line for line in api if line.startswith(('spatial:', 'layers3d:', 'tree:', 'vector:')))
    return ((ROOT/'drawing.md').read_text()+'\nFor a matched range search you can use vector for a custom representation or the envelope {\"op\":\"panel\",\"kind\":\"spatial\",...}. For a spatial panel the ' 
            'windows map contains only independent search inputs. Group and cell bounds come from the view declarations. Include just the stated searches. Preserve nested cell addresses with the cells field when only membership is given. Choose gap windows fully between child bounds. You can follow it with '
            'one layers3d or tree panel if it explains materially different state. '
            'Return only these supported panel commands or noop.\n'+capabilities)


def revision():
    return hashlib.sha256(instructions().encode() + Path(__file__).read_bytes()).hexdigest()[:12]


def lookup(query=''):
    """All query terms must occur in the record. An empty query returns the catalog."""
    terms = re.findall(r'\w+', query.casefold())
    records = json.loads((ROOT / 'harness-memory.json').read_text())
    contract = (ROOT / 'drawing-api.md').read_text()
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
