"""Measure the label-clearance candidate on saved figures, without changing the renderer.

    .venv/bin/python evaluation/engineering/label-clearance/measure.py

Writes found.json: for each run with one vector panel, the labels that a dark stroke comes within MARGIN units of
without crossing, with the label's box and the nearest gap. The candidate is applied in a patched copy of
finish_svg loaded under its own name; the real module is untouched.
"""
import json
from pathlib import Path
import re
import sys
import types

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import vector_panel  # noqa: E402

MARGIN = 2.5
HERE = Path(__file__).resolve().parent
found_now = []

source = (ROOT / 'vector_panel.py').read_text()
old = "        crossing = [seg for at, seg in zip(painted, segments) if _crosses(seg[0], seg[1], box) and not hidden(at)]\n"
new = old + ("        grown = (box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN)\n"
             "        near = [seg for at, seg in zip(painted, segments) if not seg[2] and not hidden(at)\n"
             "                and _crosses(seg[0], seg[1], grown) and not _crosses(seg[0], seg[1], box)]\n"
             "        if near and all(s[2] for s in crossing):\n"
             "            FOUND.append(dict(label=' '.join((node.get('aria-label') if formula else ''.join(node.itertext())) or ''),\n"
             "                              box=[round(v, 1) for v in box], strokes=[[list(map(float, s[0])), list(map(float, s[1]))] for s in near[:3]]))\n")
assert source.count(old) == 1
probe = types.ModuleType('vector_panel_probe')
probe.__file__ = str(ROOT / 'vector_panel.py')   # The QuickJS step runs the real module file, which is unchanged.
probe.__dict__.update(MARGIN=MARGIN, FOUND=found_now)
exec(compile(source.replace(old, new), 'vector_panel_probe', 'exec'), probe.__dict__)


def main():
    results = {}
    for path in sorted((ROOT / 'evaluation/engineering/library-ablation').glob('*/runs/*.json')):
        record = json.loads(path.read_text())
        panels = [c for c in record.get('commands') or [] if c.get('op') == 'panel']
        if len(panels) != 1 or panels[0].get('kind') != 'vector':
            continue
        found_now.clear()
        try:
            probe._vector_layout.cache_clear()
            probe.vector(panels[0])
        except Exception as error:   # A rejected figure has no labels to measure.
            results[str(path.relative_to(ROOT))] = dict(error=str(error)[:200])
            continue
        results[str(path.relative_to(ROOT))] = dict(height=panels[0].get('height'), near=list(found_now))
    (HERE / 'found.json').write_text(json.dumps(results, ensure_ascii=False, indent=1) + '\n')
    drawn = [r for r in results.values() if 'near' in r]
    flagged = [r for r in drawn if r['near']]
    print(f"{len(drawn)} figures measured, {len(flagged)} with a near stroke, {sum(len(r['near']) for r in drawn)} labels.")


if __name__ == '__main__':
    main()
