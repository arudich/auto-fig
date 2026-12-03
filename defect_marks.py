"""Where the machine check's findings lie in an exported PNG, and what a later draw did with each one.

The check works in canvas units. The reader looks at the PNG. marks() places each finding on the PNG,
and outcome() compares a first draw with a redraw of the same figure, finding by finding.
"""
from difflib import SequenceMatcher

import layout_audit


def marks(command, placement):
    """The findings for one vector panel, each with its box as fractions of the exported PNG.

    PLACEMENT is what export_trial.export reports: the plate height, where it put the panel and the headline.
    Returns None for a command the check does not read.
    """
    found = layout_audit.report(command)
    if found is None or len(placement.get('images') or []) != 1:
        return None
    left, top, width, height = found['view']
    x, y, w, h = placement['images'][0]
    scale = min(w / width, h / height)   # The plate fits the canvas inside its slot and centres it.
    dx, dy = x + (w - width * scale) / 2 - left * scale, y + (h - height * scale) / 2 - top * scale
    tall = placement['height']
    on_png = lambda box: None if box is None else [round(v, 4) for v in (
        (dx + box[0] * scale) / 1000, (dy + box[1] * scale) / tall, (dx + box[2] * scale) / 1000, (dy + box[3] * scale) / tall)]
    headline = placement.get('headline')
    headline = headline and [round(v, 4) for v in (headline[0] / 1000, headline[1] / tall, headline[2] / 1000, headline[3] / tall)]
    return dict(defects=[dict(item, box=headline if item['kind'] == 'headline' else on_png(item['box'])) for item in found['defects']],
                places=[[label, on_png(box)] for label, box in found['places']], headline=headline, height=tall)


def _key(defect):
    return (defect['kind'],) if defect['kind'] == 'headline' else (defect['kind'], *sorted(defect['labels']))


def _same_labels(defect, later):
    """Where the labels of a first-draw finding lie in a later draw: (box, 'label' or 'reworded'), or (None, None).

    A label is taken where it lies nearest its first place. A label the drawer rewrote is matched to the
    later label with the most similar text, if more than half of it is the same.
    """
    if defect['kind'] == 'headline':
        return later.get('headline'), 'reworded'
    centre = lambda box: ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    start = centre(defect['box']) if defect['box'] else (.5, .5)
    near = lambda box: (centre(box)[0] - start[0]) ** 2 + (centre(box)[1] - start[1]) ** 2
    placed = [(name, box) for name, box in later['places'] if box]
    boxes, how = [], 'label'
    for label in defect['labels']:
        found = [box for name, box in placed if name == label]
        if not found:
            alike = [(SequenceMatcher(None, label, name).ratio(), -near(box), box) for name, box in placed]
            best = max(alike, default=(0, 0, None))
            if best[0] <= .5:
                return None, None
            found, how = [best[2]], 'reworded'
        boxes.append(min(found, key=near))
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)], how


def outcome(first, later):
    """What a redraw did with each finding of the first draw.

    Returns then, one entry for each first finding in order, and new, the indexes of the redraw's own
    findings that the first draw did not have. An entry has status 'left' when the redraw has a finding
    of the same kind on the same labels, and 'fixed' otherwise. Its box says where to look in the redraw,
    and how says why: 'defect' (the finding that is left), 'label' (the same labels, where they are now),
    'reworded' (the most similar labels, because the drawer rewrote them), or 'place' (no such label is
    left, so this is the first draw's place).
    """
    pool = {}
    for index, defect in enumerate(later['defects']):
        pool.setdefault(_key(defect), []).append(index)
    then = []
    for defect in first['defects']:
        same = pool.get(_key(defect))
        if same:
            index = same.pop(0)
            then.append(dict(status='left', box=later['defects'][index]['box'], how='defect', now=index))
            continue
        box, how = _same_labels(defect, later)
        if box is None and defect['box']:   # The same place on the later picture, which may be taller or shorter.
            grow = first['height'] / later['height']
            box = [defect['box'][0], round(defect['box'][1] * grow, 4), defect['box'][2], round(defect['box'][3] * grow, 4)]
        then.append(dict(status='fixed', box=box, how=how or 'place'))
    return dict(then=then, new=sorted(index for rest in pool.values() for index in rest))
