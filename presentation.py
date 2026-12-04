"""Apply a compact presentation edit against the displayed scene."""
import json
import re

from figures import TONES, words
from evidence_frames import FRAME_VIEW_FIELDS

FRAME_FIELDS = {'headline','title','key','setup','footer','x','y','limits','equal','layout','base','points','functions','roles'}
COMPOSITION_FIELDS = {'headline','title','key','rows','roles','numbered','data'}


def updated_fields(before,changes,allowed):
    if not isinstance(changes,dict) or set(changes)-allowed:
        raise ValueError('Supply only editable fields for the shared data or a numbered view.')
    updated=dict(before,**changes)
    for field in ('points','functions','move','roles'):
        if field not in changes:
            continue
        after=changes[field]
        if not isinstance(after,dict):
            raise ValueError(f'{field} changes must be an object keyed by name.')
        previous=before.get(field,{})
        mapping={**previous,**after}
        if field=='points':
            for name,value in after.items():
                old=previous.get(name)
                if isinstance(old,list) and len(old)==3 and isinstance(value,list) and len(value)==2:
                    mapping[name]=[*value,old[2]]
        updated[field]=mapping
    return updated


def edit_frames(panel, command):
    views=command.get('views',{})
    changes=command.get('set',{})
    if not isinstance(views,dict) or not (changes or views):
        raise ValueError('Supply shared changes in set or per-view changes in views.')
    panel=updated_fields(panel,changes,FRAME_FIELDS)
    frames=list(panel['frames'])
    index={str(i):i for i in range(len(frames))}
    if set(views)-index.keys():
        raise ValueError('Use existing zero-based view numbers.')
    for key,fields in views.items():
        i=index[key]
        frames[i]=updated_fields(frames[i],fields,FRAME_VIEW_FIELDS)
    return dict(panel,frames=frames)


def edit_composition(panel, command):
    changes = command.get('set', {})
    edits = command.get('blocks', {})
    if (not isinstance(changes, dict) or changes.keys() - COMPOSITION_FIELDS or
            not isinstance(edits, dict) or not (changes or edits)):
        raise ValueError('Supply figure changes in set or block changes keyed by name in blocks.')
    updated = dict(panel, **changes)
    for field in ('roles', 'data'):
        if field not in changes:
            continue
        if not isinstance(changes[field], dict):
            raise ValueError(f'{field} changes must be an object keyed by name.')
        merged = dict(panel.get(field, {}))
        for name, value in changes[field].items():
            old = merged.get(name)
            if field == 'roles' and isinstance(old, list) and isinstance(value, str):
                value = [value, old[1]]
            merged[name] = value
        updated[field] = merged
    blocks = dict(panel['blocks'])
    for name, changes in edits.items():
        if changes is None and name in blocks:
            del blocks[name]
        elif isinstance(changes, dict):
            before = blocks.get(name, {})
            same_kind = changes.get('kind', before.get('kind')) == before.get('kind')
            blocks[name] = dict(before if same_kind else {}, **changes)
        else:
            raise ValueError('Edit blocks with an object or remove an existing block with null.')
    return dict(updated, blocks=blocks)


ESCAPED_BACKSLASH = re.compile(r'\\u005[cC]')   # A backslash that the drawer wrote as its escape.
BACKSLASHES = re.compile(r'\\+')


def as_written(program, find, put):
    """Return an edit anchor and its replacement in the form the program uses for backslashes.

    A drawer copies a formula as it reads, or escapes its backslashes once more than the program does.
    When the anchor is absent, but one place in the program differs from it only in the number of
    backslashes, by one factor in every run, that place is the anchor. A replacement written the same
    way as the anchor gets the same change.
    """
    if find in program or '\\' not in find:
        return find, put
    plain = ESCAPED_BACKSLASH.sub(lambda _: '\\', find)
    places = list(re.finditer(r'(\\+)'.join(re.escape(part) for part in BACKSLASHES.split(plain)), program))
    if len(places) != 1:
        return find, put
    factors = {len(there) / len(here) for here, there in zip(BACKSLASHES.findall(plain), places[0].groups())}
    if len(factors) != 1:
        return find, put
    factor = factors.pop()
    if plain == find and factor != 1:
        if any(len(run) * factor % 1 for run in BACKSLASHES.findall(put)):
            return find, put
        put = BACKSLASHES.sub(lambda m: '\\' * int(len(m[0]) * factor), put)
    return places[0][0], put


def edited_panels(command, scene, previous_vector_edit=None):
    target = command.get('id', '*')
    panels = [p for p in scene.values() if p.get('op') == 'panel' and target in ('*', p['id'])]
    if not panels:
        raise ValueError('No displayed panel matches the edit.')
    if command['op']=='editFrames':
        if target=='*' or panels[0].get('kind')!='frames':
            raise ValueError('Select one displayed frames panel to edit.')
        return [edit_frames(panels[0],command)]
    if command['op']=='editComposition':
        if target=='*' or panels[0].get('kind')!='composition':
            raise ValueError('Select one displayed composition panel to edit.')
        return [edit_composition(panels[0],command)]
    if command['op'] == 'editVector':
        if target=='*' or panels[0].get('kind')!='vector':
            raise ValueError('Select one displayed vector panel to edit.')
        # A change of the headline, title or height alone needs no program replacement.
        edits=command.get('edits',[] if any(field in command for field in ('headline','title','height')) else None)
        if not isinstance(edits,list) or not (0 if any(field in command for field in ('headline','title','height')) else 1)<=len(edits)<=24:
            raise ValueError('Supply 1–24 exact program replacements, or a new headline, title or height.')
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
            if edit['find']==edit['put']:
                continue   # It changes nothing wherever it stands, so its anchor need not be one place.
            find,put=as_written(program,edit['find'],edit['put'])
            if program.count(find)!=1:
                shown=find if len(find)<=80 else find[:77]+'...'
                raise ValueError(f'Vector edit anchor must occur exactly once in the current program. The anchor {json.dumps(shown,ensure_ascii=False)} '
                                 f'occurs {program.count(find)} times. Copy a longer fragment that occurs once.')
            program=program.replace(find,put,1)
        panel['program']=program
        if 'title' in command:
            title=command['title']
            if not isinstance(title,str):raise ValueError('Expected a panel title string.')
            words(title,80)
            panel['title']=title
            if not title:panel.pop('titleRole',None)
        if 'headline' in command:
            headline=command['headline']
            if not isinstance(headline,str) or not headline.strip():raise ValueError('Expected a headline.')
            words(headline,120)
            panel['headline']=headline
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
