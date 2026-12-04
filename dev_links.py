"""A few fixed links, /1 /2 /3, that stay open in the reader's browser while the pages behind them change.

dev_links.py                     list the links
dev_links.py 1 TARGET "Label"    point /1 at a page of this site, such as "ablation.html?study=pipeline-2"

The reader keeps one tab for each link. An open tab shows the new page by itself when its link is pointed elsewhere.
"""
from datetime import datetime
import json
import re
import sys

from providers import ROOT

FILE = ROOT / '.local' / 'dev-links.json'
SLOTS = '123456789'
# A page of this site: a relative path, then an optional query and fragment.
TARGET = re.compile(r'(?P<path>[A-Za-z0-9_\-][A-Za-z0-9_.\-/]*)(\?[^\s#]*)?(#\S*)?')
KEPT = 3   # Earlier pages of a link that the record keeps.


def slots():
    try:
        told = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in told.items() if k in SLOTS and isinstance(v, dict) and valid(v.get('target'))}


def valid(target):
    found = TARGET.fullmatch(target) if isinstance(target, str) else None
    path = found and found['path']
    return bool(path) and '..' not in path and '//' not in path and path not in SLOTS


def point(slot, target, label):
    slot, target, label = str(slot), target[target.startswith('/'):], ' '.join(label.split())
    if len(slot) != 1 or slot not in SLOTS:
        raise ValueError('A link is one digit from 1 to 9.')
    if not valid(target):
        raise ValueError('The target must be a page of this site, such as review.html?room=demo.')
    if not label:
        raise ValueError('Give the page a short label.')
    told = slots()
    old = told.get(slot)
    if old and (old['target'], old['label']) == (target, label):
        return told
    before = ([{k: old[k] for k in ('target', 'label', 'set')}] + old.get('before', []))[:KEPT] if old else []
    told[slot] = dict(target=target, label=label, set=datetime.now().astimezone().isoformat(), before=before)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    scratch = FILE.with_suffix('.tmp')
    scratch.write_text(json.dumps(told, indent=2, ensure_ascii=False) + '\n')
    scratch.replace(FILE)
    return told


if __name__ == '__main__':
    if len(sys.argv) == 4:
        point(*sys.argv[1:])
    elif len(sys.argv) != 1:
        sys.exit(__doc__)
    for slot, told in sorted(slots().items()):
        print(f"/{slot}  {told['label']}  ->  {told['target']}  (set {told['set']})")
