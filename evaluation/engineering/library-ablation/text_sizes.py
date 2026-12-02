"""Report the size of each phrase (three or more words) in the saved figures of a study.

Usage: .venv/bin/python evaluation/engineering/library-ablation/text_sizes.py STUDY [STUDY ...] [--arm studio] [--floor 14]
For each run with a figure: number of phrases, how many are below the floor, the smallest and the median size,
and the reader's glance score if the study has one. Sizes are canvas units of the 1000-unit-wide figure.
Typeset formula labels are not counted.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import vector_panel  # noqa: E402


def phrase_sizes(command):
    svg = vector_panel.vector_layout(command)[0]
    sizes = []
    for tag, node, *_ in vector_panel._leaves(ElementTree.fromstring(svg)):
        if tag == 'text' and len(''.join(node.itertext()).split()) >= 3:
            sizes.append(float(node.get('font-size') or 0))
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('studies', nargs='+')
    parser.add_argument('--arm')
    parser.add_argument('--floor', type=float, default=14)
    args = parser.parse_args()
    for name in args.studies:
        study = Path(__file__).parent / name
        glance = {}
        if (study / 'glances.jsonl').exists():
            for line in (study / 'glances.jsonl').read_text().splitlines():
                glance[json.loads(line)['run']] = json.loads(line)['score']
        for path in sorted((study / 'runs').glob('*.json')):
            record = json.loads(path.read_text())
            if args.arm and record.get('arm') != args.arm:
                continue
            sizes = []
            try:
                for command in record.get('commands') or []:
                    if command.get('kind') == 'vector':
                        sizes += phrase_sizes(command)
            except Exception as error:
                print(f'{name}/{path.stem:44} no figure: {str(error)[:60]}')
                continue
            if sizes:
                print(f'{name}/{path.stem:44} phrases {len(sizes):3}  below {args.floor:g}: '
                      f'{sum(s < args.floor for s in sizes):3}  min {min(sizes):4.1f}  '
                      f'median {statistics.median(sizes):4.1f}  glance {glance.get(path.stem, "-")}')


if __name__ == '__main__':
    main()
