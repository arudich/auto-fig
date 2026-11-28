"""Run preregistered independent follow-ups to an exported, explicitly graded pair."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT))
from evaluation.learning.repair import edit, read

source = ROOT/'evaluation/engineering/native-sheet/matched-filter--luna--sheet.json'
human = ROOT/'evaluation/grader/pulse-alignment/human-outcome.json'
scan = ROOT/'evaluation/engineering/label-bounds'/source.name
GUIDE = ('Revise your figure for the same original question. Keep the original example, calculation and working parts. '
         'Both previous versions need revision. Here are the reader ratings of the displayed version on a 0–3 scale, '
         'and potential text collisions measured in its PNG. Inspect the picture yourself. Make the evidence legible.')
CONSEQUENCE = (' Identify the decision the picture is meant to make intelligible. Where a reader must choose between '
               'possible outcomes, put the evidence for one meaningful alternative next to the evidence for the chosen '
               'outcome. Let the reader see how the same operation produces each result. Use the subject’s natural '
               'representation, leave space for labels and derive every comparison from the original data.')

if __name__=='__main__':
    outcome = read(human)
    digest = hashlib.sha256(source.with_suffix('.png').read_bytes()).hexdigest()
    if outcome['readerChoice']!='after' or outcome['hashes'][1]!=digest or read(scan)['sourcePngSha256']!=digest:
        raise ValueError('This study requires the reader-selected archived PNG.')
    evidence=dict(readerOutcome=str(human.relative_to(ROOT)),preferenceEvent=outcome['event'],measurement=str(scan.relative_to(ROOT)))
    ratings={k:v['value'] for k,v in outcome['judgments']['after'].items() if k!='decision'}
    base=GUIDE+'\n'+json.dumps(dict(ratings=ratings,labels=read(scan)['layout']['panels']),ensure_ascii=False)
    for arm in read(HERE/'plan.json')['arms']:
        out=HERE/f'matched-filter--luna--{arm}.json'
        if not out.exists():
            edit(source,out,base+(' '+CONSEQUENCE if arm=='consequence' else ''),arm,evidence)
