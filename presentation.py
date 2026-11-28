"""Apply a compact presentation edit against the displayed scene."""
from figures import TONES, words


def edited_panels(command, scene):
    target = command.get('id', '*')
    panels = [p for p in scene.values() if p.get('op') == 'panel' and target in ('*', p['id'])]
    if not panels:
        raise ValueError('No displayed panel matches the edit.')
    if command['op'] == 'caption':
        field = command.get('field')
        if target == '*' or field not in ('title', 'headline', 'key'):
            raise ValueError('Specify one panel and a title, headline or key.')
        value = command['text']
        if not isinstance(value,str):
            raise ValueError('Caption text must be a string.')
        words(value, {'title':80,'headline':120,'key':160}[field])
        return [dict(panels[0], **{field:value})]
    source = command.get('from')
    dest = command.get('to',source)
    source = 'orange' if source=='brown' else source
    dest = 'orange' if dest=='brown' else dest
    pattern = command.get('pattern')
    if source not in TONES or dest not in TONES or pattern not in (None,'solid','stripes','dots'):
        raise ValueError('Use a known highlight color and solid, stripes or dots.')
    result=[]
    for p in panels:
        palette=dict(p.get('appearance',{}))
        for original in TONES:
            current=palette.get(original,{})
            if current.get('tone',original)==source:
                palette[original]={'tone':dest,'pattern':pattern or current.get('pattern','solid')}
        result.append(dict(p,appearance=palette))
    return result


def quick_recolor(text, scene):
    """Resolve an unambiguous whole-figure recolor without a network round trip."""
    import re
    if not any(p.get('op')=='panel' for p in scene):
        return None
    colors='|'.join((*TONES,'brown'))
    marks=r'(?:highlight(?:s|ing)?|accents?)'
    match=re.fullmatch(rf'(?:please )?(?:change|turn|recolor|switch|make) all (?:the )?({colors}) {marks} (?:to )?({colors})(?: {marks})?[.!]?',text.strip(),re.I)
    if match:
        source,dest=match.groups()
        return {'op':'restyle','id':'*','from':source.lower(),'to':dest.lower()}
    return None
