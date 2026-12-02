"""Mechanical legibility findings for a rendered vector panel.

The audit reads the SVG the renderer produced, so it sees fitted and moved labels where the
reader sees them. It reports text drawn over other text, text cut by the canvas or by its
view, and how much there is to read. It does not judge the explanation.
"""
import re
from xml.etree import ElementTree

from vector_labels import labels_collide, text_box

SVG = '{http://www.w3.org/2000/svg}'
PAD = (3, 2)  # text_box adds this margin on each side.


def _texts(node, dx, dy, clip, out):
    for child in node:
        tag = child.tag.replace(SVG, '')
        if tag == 'svg':
            x, y = float(child.get('x', 0)), float(child.get('y', 0))
            inner = (dx + x, dy + y, dx + x + float(child.get('width', 0)), dy + y + float(child.get('height', 0)))
            _texts(child, dx + x, dy + y, inner if child.get('overflow') == 'hidden' else clip, out)
        elif tag == 'g' and child.get('role') == 'img':
            # A typeset formula: its glyph outline is drawn upward from a translated baseline.
            shift = re.search(r'translate\(\s*(\S+?)[ ,]+(\S+?)\s*\)', child[0].get('transform', '')) if len(child) else None
            values = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?(?:e-?\d+)?', child[0].get('d', ''))] if shift else []
            box = None
            if len(values) > 1:
                x, y = float(shift.group(1)) + dx, float(shift.group(2)) + dy
                box = (x + min(values[::2]), y - max(values[1::2]), x + max(values[::2]), y - min(values[1::2]))
            out.append(dict(label=child.get('aria-label', ''), box=box, clip=clip, formula=1))
        elif tag == 'g':
            _texts(child, dx, dy, clip, out)
        elif tag == 'text':
            label = ''.join(child.itertext())
            box = text_box(child.attrib, label) if label.strip() else None
            if box:
                box = (box[0] + PAD[0] + dx, box[1] + PAD[1] + dy, box[2] - PAD[0] + dx, box[3] - PAD[1] + dy)
            out.append(dict(label=label, box=box, clip=clip))


# A slash with a bracketed group, a root or a norm beside it is a division the reader must parse by eye.
# A slash between two numbers, two symbols or two units is simple.
SLASH_DIVISION = re.compile(r'[)}\]‖|]\s*/|/\s*(?:[({\[‖|√]|\\(?!,|;|!|\s))')
# A value the program failed to compute, printed as it is.
BROKEN_VALUE = re.compile(r'\bNaN|\bundefined\b|\[object ')
HEADLINE_LIMIT = 50   # About 55 characters fit on one line above the figure; the reader asked for one line.


def audit(svg, headline=''):
    """Return {'overlaps': [...], 'clipped': [...], 'crossed': [...], 'words': n, 'labels': n, 'longest': n,
    'headlineChars': n, 'longHeadline': bool, 'slashDivisions': [...], 'brokenValues': [...]}.

    overlaps counts plain labels and typeset formulas. brokenValues lists labels that print NaN or undefined.

    slashDivisions lists labels that write a division with a slash beside a bracket, root or norm.

    crossed lists labels a line or curve runs through; the renderer has outlined them.
    """
    root = ElementTree.fromstring(svg)
    width, height = float(root.get('width')), float(root.get('height'))
    items = []
    _texts(root, 0, 0, (0, 0, width, height), items)
    boxed = [item for item in items if item['box']]
    clipped = [item['label'] for item in boxed
               if item['box'][0] < item['clip'][0] - 2 or item['box'][1] < item['clip'][1] - 2
               or item['box'][2] > item['clip'][2] + 2 or item['box'][3] > item['clip'][3] + 2]
    overlaps = []
    for i, a in enumerate(boxed):
        for b in boxed[i + 1:]:
            w = min(a['box'][2], b['box'][2]) - max(a['box'][0], b['box'][0])
            h = min(a['box'][3], b['box'][3]) - max(a['box'][1], b['box'][1])
            if w <= 0 or h <= 0:
                continue
            smaller = min((x['box'][2] - x['box'][0]) * (x['box'][3] - x['box'][1]) for x in (a, b))
            formulas = a.get('formula', 0) + b.get('formula', 0)
            if (formulas or w * h > .12 * smaller) and labels_collide(a['box'], b['box'], formulas):
                overlaps.append([a['label'], b['label']])
    counts = [len(re.findall(r"[^\W_]+(?:['’.-][^\W_]+)*", item['label'])) for item in items]
    crossed = [''.join(node.itertext()) for node in root.iter(SVG + 'text') if node.get('paint-order') == 'stroke']
    return dict(overlaps=overlaps, clipped=clipped, crossed=crossed, labels=len(items),
                words=sum(counts) + len(headline.split()), longest=max(counts, default=0),
                headlineChars=len(headline), longHeadline=len(headline) > HEADLINE_LIMIT,
                slashDivisions=[item['label'] for item in items if SLASH_DIVISION.search(item['label'])],
                brokenValues=[item['label'] for item in items if BROKEN_VALUE.search(item['label'])])


def audit_command(command):
    """Audit one top-level vector panel command; other kinds return None."""
    if not isinstance(command, dict) or command.get('kind') != 'vector':
        return None
    from vector_panel import vector
    return audit(vector(command), str(command.get('headline', '')))
