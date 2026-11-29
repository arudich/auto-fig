"""Compare Sol’s requested block order with the compiled layout on the same commands."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from app import events
from composition import read_plan


def requested_groups(spec):
    rows, _ = read_plan(spec)
    return [[name for stack, _ in row for name in stack] for row in rows]


def rendered_groups(spec):
    return [[block['id'] for block in row['blocks']] for row in spec['layoutSummary']]


def compare():
    rows = []
    unparsed = []
    for folder in sorted(HERE.iterdir()):
        frozen = folder / 'frozen.json'
        if not frozen.is_file():
            continue
        plan = json.loads(frozen.read_bytes())
        if not isinstance(plan, dict) or 'plan' not in plan:
            continue
        for path in sorted(folder.glob('*--sol--*.json')):
            record = json.loads(path.read_bytes())
            raw = record.get('rawOutput', '')
            try:
                spec = json.JSONDecoder().raw_decode(raw.lstrip())[0]
            except ValueError:
                unparsed.append(str(path.relative_to(ROOT)))
                continue
            if not isinstance(spec, dict) or spec.get('kind') != 'composition':
                continue
            observation = dict(source=str(path.relative_to(ROOT)), live=record['status'])
            try:
                requested = requested_groups(spec)
                event = next(events([raw]))
                rendered = rendered_groups(event['command'])
                if sum(requested, []) != sum(rendered, []):
                    raise ValueError('The compiled figure reordered or lost a requested block.')
                observation.update(requested=requested, rendered=rendered, status='fits' if requested==rendered else 'reflows',
                                   blocks=len(sum(rendered, [])), height=event['command']['height'])
            except (ValueError, KeyError, TypeError, RuntimeError) as error:
                observation.update(status='rejected',error=str(error))
            rows.append(observation)
    return dict(statuses=Counter(row['status'] for row in rows), unparsedFirstCommands=unparsed, attempts=rows)


if __name__ == '__main__':
    print(json.dumps(compare(), ensure_ascii=False, indent=2))
