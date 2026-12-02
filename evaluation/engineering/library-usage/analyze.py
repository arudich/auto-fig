"""Trace each plotting-library feature through model runs and review chains.

A feature is a panel kind, a composition block kind, or a helper call in a vector program
(fig.name, or a chart mapping method such as f.step). For each feature this reports:

- live use: model-authored run records that use it (local replays excluded), by model;
- failures: those runs that ended with an error or a rejected command;
- review chains: model-written revisions whose parent used the feature, split into kept,
  and dropped while the child kept drawing with hand-written vector code ("replaced");
- approved: revisions whose latest reader decision is slide-ready.

The user's rule: never used or never working -> remove; used then replaced -> improve.
Usage: .venv/bin/python evaluation/engineering/library-usage/analyze.py [--json OUT]
"""
import argparse
import collections
import glob
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HELPER = re.compile(r'\bfig\.(\w+)\s*\(')
METHOD = re.compile(r'\.(at|path|curve|band|step|stepBand|guide|gap|scatter|symbol|motion|triad|line|arrow|label|box|faces|x)\s*\(')
MAPPED = re.compile(r'\b(?:const|let|var)\s+(\w+)\s*=\s*fig\.(?:axes|frame|space3d|heatmap|mirrorBars|strip|sampleTrace)\s*\(')


def program_features(program):
    found = {'fig.' + name for name in HELPER.findall(program)}
    mapped = set(MAPPED.findall(program))
    if mapped:
        # Count chart methods only on objects returned by mapping helpers.
        pattern = re.compile(r'\b(?:' + '|'.join(map(re.escape, mapped)) + r')\.(\w+)\s*\(')
        found |= {'map.' + name for name in pattern.findall(program)}
    return found


def features(commands):
    found = set()
    for command in commands or []:
        if not isinstance(command, dict) or command.get('op') not in ('panel', None):
            continue
        kind = command.get('kind')
        if isinstance(kind, str):
            found.add('kind:' + kind)
        programs = [command.get('program')]
        for block in (command.get('blocks') or {}).values() if isinstance(command.get('blocks'), dict) else ():
            if isinstance(block, dict):
                if isinstance(block.get('kind'), str):
                    found.add('block:' + block['kind'])
                programs.append(block.get('program'))
        for program in programs:
            if isinstance(program, str):
                found |= program_features(program)
    return found


def is_model(name):
    name = str(name or '')
    return name.startswith(('gpt-', 'claude-'))


def runs():
    """Model-authored first draws and revisions from archived run records."""
    for path in glob.glob(str(ROOT / 'evaluation/**/*.json'), recursive=True):
        try:
            record = json.loads(Path(path).read_text())
        except (ValueError, OSError):
            continue
        if not isinstance(record, dict) or not isinstance(record.get('commands'), list):
            continue
        if not is_model(record.get('model')) or record.get('replayOf'):
            continue
        failed = bool(record.get('error') or record.get('rejected') or record.get('exportError'))
        yield path, record['model'], features(record['commands']), failed


def chains(db_path):
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    revisions = {(r['room'], r['id']): r for r in db.execute('SELECT room,id,parent,model,scene FROM revisions')}
    decisions = {}
    for row in db.execute("SELECT room,revision,value FROM feedback WHERE kind='decision' ORDER BY created, rowid"):
        decisions[(row['room'], row['revision'])] = row['value']
    for key, row in revisions.items():
        parent = revisions.get((row['room'], row['parent'])) if row['parent'] else None
        yield dict(key=key, model=row['model'], features=features(json.loads(row['scene'])),
                   parent=features(json.loads(parent['scene'])) if parent else None,
                   approved=decisions.get(key) == 'slide-ready')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', default=str(ROOT / '.local/reviews.sqlite'))
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    table = collections.defaultdict(lambda: dict(live=0, failed=0, models=collections.Counter(),
                                                 kept=0, replaced=0, dropped=0, approved=0, examples=[]))
    total_runs = 0
    for path, model, found, failed in runs():
        total_runs += 1
        for name in found:
            row = table[name]
            row['live'] += 1
            row['failed'] += failed
            row['models'][model.split('-')[-1]] += 1
    for item in chains(args.db):
        for name in item['features']:
            table[name]['approved'] += item['approved']
        if item['parent'] is None or not is_model(item['model']):
            continue
        for name in item['parent']:
            if name in item['features']:
                table[name]['kept'] += 1
            elif 'kind:vector' in item['features'] or 'block:vector' in item['features']:
                table[name]['replaced'] += 1
                table[name]['examples'].append('/'.join(item['key']))
            else:
                table[name]['dropped'] += 1
    rows = sorted(table.items(), key=lambda kv: (-kv[1]['live'], kv[0]))
    print(f'{total_runs} model-authored runs; review chains from {args.db}\n')
    print(f"{'feature':26} {'live':>5} {'fail%':>6} {'kept':>5} {'repl':>5} {'drop':>5} {'appr':>5}  models")
    for name, row in rows:
        fail = f"{100*row['failed']/row['live']:.0f}" if row['live'] else '-'
        models = ' '.join(f'{m}:{c}' for m, c in row['models'].most_common(3))
        print(f"{name:26} {row['live']:5} {fail:>6} {row['kept']:5} {row['replaced']:5} {row['dropped']:5} {row['approved']:5}  {models}")
    if args.json:
        args.json.write_text(json.dumps({k: dict(v, models=dict(v['models'])) for k, v in table.items()}, indent=1))


if __name__ == '__main__':
    sys.exit(main())
