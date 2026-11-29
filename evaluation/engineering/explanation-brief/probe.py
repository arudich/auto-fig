"""Run the explicitly scoped projection capability probes."""
import json
from run import HERE, run

bank = {r['id']:r for r in json.loads((HERE.parent/'prompts.json').read_text())}
study = json.loads((HERE/'projection-probe.json').read_text())
api = (HERE.parents[2]/'drawing-api.md').read_text().splitlines()
schema = next(line for line in api if line.startswith('projection:'))
for case in study['cases']:
    key = case['id']
    row = bank[key] if key in bank else case
    contract = ('Use this drawing operation for the first figure. Output exactly one JSON object with '
                'op="panel", id, kind="projection", headline (the main lesson), title, key and the data fields below. '
                'Use the key to connect the pictured quantities to the reader’s original question. '
                'Use plain Unicode notation; no prose outside the object.\n' + schema)
    if case['useBrief']:
        contract += '\nPrivate editorial brief:\n' + json.loads((HERE/(key+'--sol--brief.json')).read_text())['rawOutput']
    run(row,'luna','projection-probe',HERE,75,contract_override=contract)
