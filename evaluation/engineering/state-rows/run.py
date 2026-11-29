"""Run a matched Luna pilot while keeping the new helper opt-in."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pilot import assigned_stage, for_turn, input_context, run


def main():
    plan = json.loads((HERE / 'plan.json').read_bytes())
    bank = {row['id']: row for row in json.loads((HERE.parent / 'prompts.json').read_bytes())}
    for index, case in enumerate(plan['cases']):
        row = bank[case['id']]
        if assigned_stage(row) != plan['frozenStage']:
            raise ValueError('The study uses development cases only.')
        baseline = for_turn(input_context([], [], row['prompt']))
        arms = [('baseline', baseline), ('rows', baseline + '\n' + plan['api'])]
        for condition, contract in (arms if index == 0 else reversed(arms)):
            run(row, 'luna', condition, HERE, 70, contract_override=contract)


if __name__ == '__main__':
    main()
