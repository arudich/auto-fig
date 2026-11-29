"""Run the two predeclared development comparisons with resumable, immutable calls."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pilot import MODELS, assigned_stage, deadline, for_turn, input_context, run, stream_http

plan = json.loads((HERE / 'plan.json').read_text())


def brief(row):
    path = HERE / (row['id'] + '--sol--brief.json')
    if not path.exists():
        record = dict(id=row['id'], condition='editorial planning', model=MODELS['sol'],
                      instructions=plan['planner'], prompt=row['prompt'], commands=[], phase='planning', status='running')
        with path.open('x') as f:
            json.dump(record, f)
        started = time.monotonic()
        raw = []
        try:
            with deadline(65), closing(stream_http('direct', row['prompt'], lambda u: record.update(usage=u),
                       model=MODELS['sol'], instructions_override=plan['planner'], output_limit=550)) as stream:
                raw.extend(stream)
            if not ''.join(raw).strip():
                raise ValueError('Empty editorial brief')
            record.update(status='complete', totalMs=round((time.monotonic()-started)*1000))
        except Exception as exc:
            record.update(status='failed', error=str(exc))
        record.update(rawOutput=''.join(raw), elapsedMs=round((time.monotonic()-started)*1000))
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
    return json.loads(path.read_text())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--representation', action='store_true', help='Run the separately declared data-based follow-up')
    args = parser.parse_args()
    followup = json.loads((HERE / 'representation.json').read_text()) if args.representation else None
    bank = {r['id']:r for r in json.loads((HERE.parent/'prompts.json').read_text())}
    for index, key in enumerate(plan['cases']):
        row = bank[key]
        assert assigned_stage(row) == 'development'
        arms = ('direct', 'planned') if index == 0 else ('planned', 'direct')
        for arm in (('planned-data',) if followup else arms):
            contract = for_turn(input_context([], [], row['prompt']))
            if arm != 'direct':
                result = brief(row)
                if result['status'] != 'complete':
                    continue
                contract += '\nPrivate editorial brief for this drawing:\n' + result['rawOutput']
            if followup:
                contract += '\n' + followup['instruction']
            run(row, 'luna', arm, HERE, 100, contract_override=contract)
