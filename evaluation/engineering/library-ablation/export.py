"""Export every run record that has panels to STUDY/figures/NAME.png. Existing PNGs are kept.

Usage (outside the restricted worker): .venv/bin/python evaluation/engineering/library-ablation/export.py STUDY
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from export_trial import export  # noqa: E402

study = Path(sys.argv[1])
(study / 'figures').mkdir(exist_ok=True)
for path in sorted((study / 'runs').glob('*.json')):
    out = study / 'figures' / (path.stem + '.png')
    record = json.loads(path.read_text())
    if out.exists() or not record.get('commands'):
        continue
    try:
        export(record, out)
        print('exported', out.name, flush=True)
    except Exception as error:
        print('FAILED', path.name, error, flush=True)
