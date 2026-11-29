"""Fit labels in two archived figures while leaving their mathematical evidence intact."""
import argparse
import json
from pathlib import Path

from controls import HERE, record_control


def boundaries(program):
    replacements = [
        ("fig.text(548,68,'A point is inside when its distance is less than $1$.',17,ink)",
         "fig.textBox([548,44,400,42],'Strictly inside means norm $<1$.',{size:17,color:ink})"),
        ("fig.text(564,y+50,eq,19,ink)",
         "fig.textBox([560,y+28,380,37],eq,{size:19,color:ink})"),
        ("fig.text(548,373,'On $(t,t)$, $P$ stops just short of the circle.',16,ink)",
         "fig.textBox([548,349,400,42],'On $(t,t)$, $P$ stops just short of the circle.',{size:16,color:ink})"),
        ("fig.text(281,531,'At $(\\\\pm1,0)$ and $(0,\\\\pm1)$, only one coordinate is nonzero. All three norms give $1$.',16,ink)",
         "fig.textBox([279,500,662,52],'At $(\\\\pm1,0)$ and $(0,\\\\pm1)$, only one coordinate is nonzero. All three norms give $1$.',{size:16,color:ink})"),
    ]
    return replace(program,replacements)


def operating_curves(program):
    return replace(program,[
        ("fig.text(831,396,'Flow Q (normalized)',15,ink,'start')",
         "fig.textBox([817,371,126,49],'Flow Q (normalized)',{size:15,color:ink})"),
    ])


def replace(program, replacements):
    for before, after in replacements:
        if program.count(before) != 1:
            raise ValueError('The archived label source changed: ' + before)
        program = program.replace(before,after)
    return program


def generate(folder):
    folder.mkdir(parents=True,exist_ok=False)
    cases = [
        ('measurements-vector','p-norm-unit-balls-diamond-disc-square',None,boundaries),
        ('measurements','pump-head-operating-point','chart',operating_curves),
    ]
    for batch, ident, block, update in cases:
        source=json.loads((HERE/batch/f'{ident}--sol--without.json').read_bytes())
        panel=json.loads(source['rawOutput'])
        record_control(folder, ident, panel['headline'], 'original', panel)
        target=panel['blocks'][block] if block else panel
        target['program']=update(target['program'])
        record_control(folder, ident, panel['headline'], 'text-boxes', panel)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    generate(parser.parse_args().folder)
