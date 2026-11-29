"""Test an approved picture as a visual reference on two independent topics."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from pilot import ROOT, assigned_stage, for_turn, input_context, run


def main():
    plan = json.loads((HERE / 'plan.json').read_bytes())
    bank = {row['id']: row for row in json.loads((HERE.parent/'prompts.json').read_bytes())}
    image = (ROOT / plan['reference']['path']).read_bytes()
    assert sha256(image).hexdigest() == plan['reference']['sha256']
    for index, case in enumerate(plan['cases']):
        row = bank[case['id']]
        assert assigned_stage(row) == 'development'
        contract = for_turn(input_context([], [], row['prompt']))
        arms = [('baseline', None), ('approved-image', image)]
        for condition, example in (arms if index == 0 else reversed(arms)):
            run(row, 'luna', condition, HERE, 80, contract_override=contract, example_png=example)


if __name__ == '__main__':
    main()
