"""Export every run record that has panels to STUDY/figures/NAME.png. Existing PNGs are kept.

For a record with one vector panel it also writes STUDY/figures/NAME.marks.json: what today's machine
check finds in the figure, with each finding's box on the PNG. A figure whose saved PNG no longer matches
today's renderer gets its marks with stale set, and the page does not outline it.

Usage (outside the restricted worker): .venv/bin/python evaluation/engineering/library-ablation/export.py STUDY [--remark]
--remark writes every marks file again, after a change to the check.
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import defect_marks  # noqa: E402
import harness  # noqa: E402
from export_trial import export  # noqa: E402


def same_picture(a, b):
    """True when two PNG files show the same figure: equal size and no pixel far apart."""
    from PIL import Image, ImageChops
    with Image.open(a) as one, Image.open(b) as two:
        if one.size != two.size:
            return False
        return (ImageChops.difference(one.convert('L'), two.convert('L')).point(lambda v: 255 if v > 48 else 0).getbbox()) is None


def main(study, remark=False):
    (study / 'figures').mkdir(exist_ok=True)
    for path in sorted((study / 'runs').glob('*.json')):
        out, noted = study / 'figures' / (path.stem + '.png'), study / 'figures' / (path.stem + '.marks.json')
        record = json.loads(path.read_text())
        panels = [c for c in record.get('commands') or [] if c.get('op') == 'panel']
        checked = len(panels) == 1 and panels[0].get('kind') == 'vector'
        if not panels or (out.exists() and (noted.exists() and not remark or not checked)):
            continue
        try:
            placement = {}
            with tempfile.TemporaryDirectory() as folder:
                fresh = Path(folder) / 'figure.png'
                export(record, fresh, placement=placement)
                stale = out.exists() and not same_picture(out, fresh)
                if not out.exists():
                    out.write_bytes(fresh.read_bytes())
                    print('exported', out.name, flush=True)
            found = defect_marks.marks(panels[0], placement) if checked else None
            if found is not None:
                noted.write_text(json.dumps(dict(found, checkedWith=harness.revision(), stale=stale), ensure_ascii=False, indent=1))
                print('marked', noted.name, len(found['defects']), 'stale' if stale else '', flush=True)
        except Exception as error:
            print('FAILED', path.name, error, flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]), '--remark' in sys.argv[2:])
