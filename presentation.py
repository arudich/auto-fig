"""Apply a compact presentation edit against the displayed scene."""
from figures import TONES, words


def edited_panels(command, scene, previous_vector_edit=None):
    target = command.get('id', '*')
    panels = [p for p in scene.values() if p.get('op') == 'panel' and target in ('*', p['id'])]
    if not panels:
        raise ValueError('No displayed panel matches the edit.')
    if command['op'] == 'editVector':
        if target=='*' or panels[0].get('kind')!='vector':
            raise ValueError('Select one displayed vector panel to edit.')
        edits=command.get('edits')
        if not isinstance(edits,list) or not 1<=len(edits)<=24:
            raise ValueError('Supply 1–24 exact program replacements.')
        panel=dict(panels[0])
        program=panel['program']
        acknowledged=set()
        if previous_vector_edit and previous_vector_edit[0]==program:
            acknowledged=previous_vector_edit[1]
        for edit in edits:
            if not isinstance(edit,dict) or not isinstance(edit.get('find'),str) or not edit['find'] or not isinstance(edit.get('put'),str):
                raise ValueError('Each vector edit needs a nonempty find string and a replacement string.')
            if edit['find'] not in program and (edit['find'],edit['put']) in acknowledged:
                continue
            if program.count(edit['find'])!=1:
                raise ValueError('Vector edit anchor must occur exactly once in the current program.')
            program=program.replace(edit['find'],edit['put'],1)
        panel['program']=program
        if 'title' in command:
            title=command['title']
            if not isinstance(title,str):raise ValueError('Expected a panel title string.')
            words(title,80)
            panel['title']=title
            if not title:panel.pop('titleRole',None)
        if 'height' in command:panel['height']=command['height']
        return [panel]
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
