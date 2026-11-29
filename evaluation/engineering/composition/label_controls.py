"""Replay two identical vector commands with either label placer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

PROGRAMS = {
    'contour-band': ('Locate the Selected Contour', """
        const blue=colors.blue.ink, orange=colors.orange.ink;
        for(let y=90;y<=270;y+=9) fig.line([100,y],[900,y],blue,2);
        fig.circle(500,180,6,orange);
        fig.callout([500,180],'Selected Contour',orange);
    """),
    'closed-section': ('Locate a Point on a Closed Section', """
        const blue=colors.blue.ink, orange=colors.orange.ink;
        fig.path([[75,150],[500,58],[925,150],[500,282]],blue,colors.blue.fill,3);
        fig.path([[105,155],[500,106],[895,155],[500,255]],blue,colors.blue.fill,2);
        const p=[335,150+(335-75)*(282-150)/(500-75)];
        fig.circle(...p,6,orange);
        fig.callout(p,'Point on the Outer Section',orange);
    """),
}


def generate(folder, renderer, arm):
    sys.path.insert(0, str(renderer))
    from export_trial import export
    from figures import render

    folder.mkdir(parents=True, exist_ok=True)
    for ident, (title, program) in PROGRAMS.items():
        path = folder / f'{ident}--local--{arm}.json'
        if path.exists():
            raise FileExistsError(path)
        command = dict(op='panel', id='main', kind='vector', headline=title, title='',
                       height=380, program=program)
        raw = json.dumps(command, ensure_ascii=False, separators=(',', ':')).encode()
        record = dict(id=ident, mode='local', model='local', condition=arm, commands=[command],
                      commandSha256=sha256(raw).hexdigest(), layout={})
        try:
            record['svgSha256'] = sha256(render(command).encode()).hexdigest()
            export(record, path.with_suffix('.png'), layout=record['layout'], stroke_audit=True)
            record['status'] = 'complete'
        except (ValueError, RuntimeError) as error:
            record.update(status='failed', error=str(error))
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
        print(ident, arm, record['status'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('arm', choices=('before', 'after'))
    parser.add_argument('--renderer', type=Path, default=ROOT)
    args = parser.parse_args()
    generate(args.folder, args.renderer, args.arm)
