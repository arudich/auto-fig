"""Run the planned comparison using unchanged prompts and one instruction addition."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pilot import assigned_stage, for_turn, input_context, run


def main():
    plan = json.loads((HERE / 'plan.json').read_bytes())
    bank = {x['id']: x for x in json.loads((HERE.parent / 'prompts.json').read_bytes())}
    for index, case in enumerate(plan['cases']):
        row = bank[case['id']]
        assert assigned_stage(row) == 'development'
        contract = for_turn(input_context([], [], row['prompt']))
        arms = [('baseline', contract), ('worked-use', contract + '\n' + plan['intervention'])]
        for condition, instructions in (arms if index == 0 else reversed(arms)):
            run(row, 'luna', condition, HERE, 80, contract_override=instructions)


if __name__ == '__main__':
    main()
