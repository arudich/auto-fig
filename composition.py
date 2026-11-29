"""Lay out a reader's sequence of figure blocks at readable physical sizes."""
from dataclasses import dataclass
import re
from xml.etree import ElementTree as ET

from drawing_roles import read_roles, resolve_tone
from evidence_frames import GRID, INK, MUTED, Svg, canonical_frame_views, frame_tone, frames_height, frames_svg, text_width, wrap
from math_labels import prepare_label, svg_math
from vector_panel import marks_svg, vector


WIDTH, MARGIN, GUTTER = 1000, 24, 26
BODY_WIDTH = WIDTH - 2 * MARGIN
KINDS = {'frames', 'matrix', 'steps', 'vector'}
IDENTIFIER = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,23}')
DATA_PATH = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,23}(?:\.(?:[A-Za-z][A-Za-z0-9_-]{0,23}|[0-9]{1,4})){0,7}')


@dataclass
class Block:
    name: str
    x: int
    y: int
    width: int
    title: list
    title_height: int
    body_height: int
    contents: dict


def block_content(value):
    if not isinstance(value, dict) or value.get('kind') not in KINDS:
        raise ValueError('Each block needs kind frames, matrix, steps or vector.')
    if 'roles' in value:
        raise ValueError('Define shared color roles once on the composition.')
    if value['kind'] == 'frames':
        return dict(value, frames=canonical_frame_views(value.get('frames')))
    return value


def shared_data(panel):
    data = panel.get('data', {})
    if (not isinstance(data, dict) or len(data) > 24 or
            not all(isinstance(key, str) and IDENTIFIER.fullmatch(key) for key in data)):
        raise ValueError('Supply up to 24 shared data values keyed by short names.')
    return data


def data_at(path, data):
    if not isinstance(path, str) or not DATA_PATH.fullmatch(path):
        raise ValueError('Use a shared data path such as samples or samples.0.')
    value = data
    for key in path.split('.'):
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif isinstance(value, list) and key.isascii() and key.isdecimal() and int(key) < len(value):
            value = value[int(key)]
        else:
            raise ValueError(f'Unknown shared data path {path!r}.')
    return value


def resolve_data(value, data, allowance):
    # Count the resolved tree, including references in multiple blocks.
    # Data is literal JSON, so a value copied from the data table cannot refer back.
    allowance[0] -= 1
    if allowance[0] < 0:
        raise ValueError('The resolved blocks contain too much shared data.')
    if isinstance(value, dict):
        if '$ref' in value:
            if len(value) != 1:
                raise ValueError('A shared data reference has only a $ref field.')
            return resolve_data(data_at(value['$ref'], data), {}, allowance)
        return {key: resolve_data(item, data, allowance) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_data(item, data, allowance) for item in value]
    if isinstance(value, str):
        allowance[0] -= len(value) // 16
        if allowance[0] < 0:
            raise ValueError('The resolved blocks contain too much shared data.')
    return value


def read_plan(panel):
    from figures import items

    blocks = panel.get('blocks')
    if not isinstance(blocks, dict) or not 1 <= len(blocks) <= 8:
        raise ValueError('Supply 1–8 blocks keyed by identifier.')
    if not all(isinstance(key, str) and IDENTIFIER.fullmatch(key) for key in blocks):
        raise ValueError('Use short identifiers for blocks.')
    rows = [[row] if isinstance(row, str) else items(row, 3) for row in items(panel.get('rows'), 8)]
    ordered = [name for row in rows for name in row]
    if not all(isinstance(name, str) for name in ordered) or sorted(ordered) != sorted(blocks):
        raise ValueError('List each block exactly once in rows.')
    if type(panel.get('numbered', False)) is not bool:
        raise ValueError('Use true or false for numbered sections.')
    data = shared_data(panel)
    allowance = [15000]
    return rows, {name: block_content(resolve_data(block, data, allowance)) for name, block in blocks.items()}


def minimum_width(block):
    kind = block['kind']
    if kind == 'frames':
        views = block['frames']
        if len(views) > 2 and block.get('layout', 'row') == 'row':
            return 888
        if len(views) > 1 and block.get('layout') != 'stack':
            return 700
        if any(len(frame.get('tracks', [])) > 1 for frame in views):
            return 720
        equal = block.get('equal', not (block.get('x') or block.get('y')))
        return 365 if equal else 415
    if kind == 'matrix':
        columns, rows, _ = matrix_data(block)
        return min(850, max(250, 68 * len(columns) + (112 if rows else 12)))
    if kind == 'steps':
        return min(BODY_WIDTH,max(260,int(step_word_width(block)+36)))
    return 260


def fitted_rows(rows, content):
    for row in rows:
        current, required = [], 0
        for name in row:
            need = minimum_width(content[name])
            if current and required + GUTTER + need > BODY_WIDTH:
                yield current
                current, required = [], 0
            required += (GUTTER if current else 0) + need
            current.append((name, need))
        yield current


def legend_layout(roles):
    x, y = MARGIN, 15
    entries = []
    for tone, label in roles.values():
        if not label:
            continue
        width = text_width(label, 17, 700) + 45
        if x + width > WIDTH - MARGIN:
            x, y = MARGIN, y + 28
        entries.append((x, y, tone, label))
        x += width
    return entries, y + 18 if entries else 0


def figure_layout(panel):
    from figures import words

    requested, content = read_plan(panel)
    roles = read_roles(panel.get('roles', {}))
    legend, y = legend_layout(roles)
    numbered = panel.get('numbered', False)
    blocks = []
    for row in fitted_rows(requested, content):
        available = BODY_WIDTH - GUTTER * (len(row) - 1)
        equal, remainder = divmod(available, len(row))
        if all(need <= equal for _, need in row):
            widths = [equal + (i < remainder) for i in range(len(row))]
        else:
            extra, remainder = divmod(available - sum(need for _, need in row), len(row))
            widths = [need + extra + (i < remainder) for i, (_, need) in enumerate(row)]
        x = MARGIN
        titles = [wrap(words(content[name].get('title', ''), 100), 23,
                       width - (54 if numbered else 12), 700) for (name, _), width in zip(row, widths)]
        title_height = max(map(len, titles)) * 28
        if title_height or numbered:
            title_height = max(28, title_height) + 16
        group=[]
        for (name, _), width, title in zip(row, widths, titles):
            spec=content[name]
            height = block_height(spec, width)
            group.append(Block(name, x, y, width, title, title_height, height, spec))
            x += width + GUTTER
        blocks.extend(group)
        y += title_height + max(block.body_height for block in group) + 25
    if y > 4800:
        raise ValueError('The composition is too tall. Combine related blocks or shorten the sequence.')
    return blocks, legend, roles, y


def block_height(block,width):
    kind=block['kind']
    if kind=='frames':
        return frames_height(block,canvas_width=width)
    if kind=='matrix':
        return matrix_layout(block,width)[-1]
    if kind=='steps':
        return steps_layout(block,width)[-1]
    h=block.get('height',250)
    if type(h) is not int or not 72<=h<=900:
        raise ValueError('Use a custom block height of 72–900.')
    return h


def composition_summary(panel):
    blocks, _, _, height = figure_layout(panel)
    rows = []
    for block in blocks:
        if not rows or rows[-1]['top'] != block.y:
            rows.append(dict(top=block.y, blocks=[]))
        rows[-1]['blocks'].append(dict(id=block.name,x=block.x,width=block.width,
                                      height=block.title_height+block.body_height))
    return dict(height=height,rows=rows)


def matrix_data(block):
    from figures import items, words

    values = [items(row, 10) for row in items(block.get('values'), 12)]
    width = len(values[0])
    if any(len(row) != width for row in values):
        raise ValueError('Use equal-width matrix rows.')
    cols = [words(label, 42) for label in items(block.get('cols', []), 10, 0)]
    rows = [words(label, 42) for label in items(block.get('rows', []), 12, 0)]
    if cols and len(cols)!=width or rows and len(rows)!=len(values):
        raise ValueError('Matrix labels must match its row and column counts.')
    return cols or ['']*width, rows, values


def matrix_layout(block,width):
    from figures import items, words

    columns, rows, values = matrix_data(block)
    left = min(width*.31, max(34, max((text_width(label,17,700) for label in rows),default=0)+16)) if rows else 4
    cell = (width-left-4)/len(columns)
    cols = [wrap(label,16,cell-9,700) for label in columns]
    top = max((sum(line_heights(lines,16,700)) for lines in cols),default=0)+12
    cells=[]
    heights=[]
    for i,row in enumerate(values):
        current=[]
        for value in row:
            if isinstance(value,list):
                content,tone=items(value,2,2)
            else:
                content,tone=value,None
            text=words(content,80) if content is not None else ''
            current.append((wrap(text,18,cell-11,700),text,tone))
        label=wrap(rows[i],17,left-8,700) if rows else []
        height=max(38,max(sum(line_heights(label,17,700)),
                          *(sum(line_heights(lines,18,700)) for lines,_,_ in current))+14)
        cells.append((label,current))
        heights.append(height)
    return cols,left,cell,top,cells,heights,top+sum(heights)+6


def line_heights(lines,size,weight):
    for line in lines:
        text,has_math=prepare_label(line)
        yield max(size+5,int(svg_math(text,size,weight)[2]+9)) if has_math else size+5


def centered_lines(svg,lines,x,y,size,color=INK,*,weight=700):
    heights=list(line_heights(lines,size,weight))
    cursor=y-sum(heights)/2
    for line,height in zip(lines,heights):
        svg.text(x,cursor+height/2,line,size,color,weight)
        cursor+=height


def matrix_svg(block,width,roles):
    cols,left,cell,y,cells,heights,height=matrix_layout(block,width)
    colors=block.get('colors',{})
    if not isinstance(colors,dict):
        raise ValueError('Matrix colors map value text to a tone or color role.')
    svg=Svg()
    for i,lines in enumerate(cols):
        centered_lines(svg,lines,left+(i+.5)*cell,y/2,16,MUTED)
    for (label,row),h in zip(cells,heights):
        centered_lines(svg,label,left/2,y+h/2,17)
        for i,(lines,value,tone) in enumerate(row):
            tone=resolve_tone(tone or colors.get(value,'neutral'),roles)
            bg,fg=frame_tone(tone)
            x=left+i*cell
            svg.draw('rect',x=x+1.5,y=y+1.5,width=cell-3,height=h-3,rx=4,
                     fill=bg,stroke=fg if tone!='neutral' else GRID,**{'stroke-width':1})
            centered_lines(svg,lines,x+cell/2,y+h/2,18,fg)
        y+=h
    return marks_svg(svg.marks,height,canvas_width=width)


def step_data(block):
    from figures import items, words

    for item in items(block.get('items'),6):
        label,value,*tone=items(item,3,2)
        yield words(label,68),words(value,320),tone[0] if tone else 'neutral'


def step_word_width(block):
    return max((text_width(word,size,weight)
                for label,value,_ in step_data(block)
                for text,size,weight in ((label,20,700),(value,18,600))
                for word in wrap(text,size,1,weight)),default=0)


def steps_layout(block,width):
    steps=[]
    raw=list(step_data(block))
    minimum=max(220,step_word_width(block)+32)
    columns=min(3,len(raw),max(1,int((width+28)/(minimum+28))))
    gutter=28 if columns>1 else 12
    card_width=(width-(columns-1)*gutter)/columns
    for title,value,tone in raw:
        labels=wrap(title,20,card_width-30,700)
        values=wrap(value,18,card_width-30,600)
        steps.append((labels,values,tone))
    rows=[steps[i:i+columns] for i in range(0,len(steps),columns)]
    heights=[max(74,max(sum(line_heights(labels,20,700))+sum(line_heights(values,18,600))+29
                        for labels,values,_ in row)) for row in rows]
    return card_width,gutter,rows,heights,sum(heights)+gutter*(len(heights)-1)+8


def steps_svg(block,width,roles):
    card,gutter,rows,heights,height=steps_layout(block,width)
    svg=Svg()
    y=4
    for steps,h in zip(rows,heights):
        for i,(labels,values,tone) in enumerate(steps):
            x=i*(card+gutter)
            bg,fg=frame_tone(resolve_tone(tone,roles))
            svg.draw('rect',x=x+1,y=y,width=card-2,height=h,rx=6,fill=bg,stroke=GRID,**{'stroke-width':1})
            cursor=y+12
            for texts,size,weight,color in ((labels,20,700,fg),(values,18,600,INK)):
                for text,line_height in zip(texts,line_heights(texts,size,weight)):
                    svg.text(x+15,cursor+line_height/2,text,size,color,weight,'start')
                    cursor+=line_height
            if i+1<len(steps):
                svg.line((x+card+4,y+h/2),(x+card+gutter-4,y+h/2),MUTED,2,arrow=True)
        y+=h+gutter
    return marks_svg(svg.marks,height,canvas_width=width)


def rename_svg_ids(root,prefix):
    identities={node.get('id'):prefix+node.get('id') for node in root.iter() if node.get('id')}
    for node in root.iter():
        if node.get('id'):
            node.set('id',identities[node.get('id')])
        for key,value in node.attrib.items():
            if 'url(#' in value:
                node.set(key,re.sub(r'url\(#([^)]*)\)',lambda m:f'url(#{identities.get(m[1],m[1])})',value))
            if key.endswith('href') and value.startswith('#') and value[1:] in identities:
                node.set(key,'#'+identities[value[1:]])


def rendered_block(block,roles):
    value,width=block.contents,block.width
    kind=value['kind']
    if kind=='frames':
        return frames_svg(value,canvas_width=width,roles=roles,embedded=True)
    if kind=='matrix':
        return matrix_svg(value,width,roles)
    if kind=='steps':
        return steps_svg(value,width,roles)
    colors={}
    for name,(tone,_) in roles.items():
        bg,fg=frame_tone(tone)
        colors[name]=dict(fill=bg,ink=fg)
    return vector(dict(value,height=block.body_height),canvas_width=width,roles=colors)


def composition_svg(panel):
    blocks,legend,roles,height=figure_layout(panel)
    svg=Svg()
    svg.draw('rect',x=0,y=0,width=WIDTH,height=height,fill='#ffffff')
    for x,y,tone,label in legend:
        bg,fg=frame_tone(tone)
        svg.draw('rect',x=x,y=y-8,width=17,height=16,rx=3,fill=bg,stroke=fg,**{'stroke-width':1})
        svg.text(x+25,y,label,17,fg,700,'start')
    for i,block in enumerate(blocks,1):
        x = block.x
        y = block.y+14
        if panel.get('numbered',False):
            svg.dot((x+14,y),13,INK,width=0)
            svg.text(x+14,y,str(i),15,'#ffffff',700)
            x+=37
        for n,line in enumerate(block.title):
            svg.text(x,y+n*28,line,23,INK,700,'start')
        if block.title_height:
            edge=block.y+block.title_height-6
            svg.line((block.x,edge),(block.x+block.width,edge),GRID,1.4)
    root=ET.fromstring(marks_svg(svg.marks,height))
    for block in blocks:
        child=ET.fromstring(rendered_block(block,roles))
        rename_svg_ids(child,block.name+'-')
        child.attrib.update(x=str(block.x),y=str(block.y+block.title_height),overflow='hidden')
        root.append(child)
    return ET.tostring(root,encoding='unicode')
