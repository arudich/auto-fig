"""Prepare masked first/final PNGs and compare saved figures with the frozen rubric."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from random import SystemRandom
import re
from statistics import median

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MASKED = ROOT/'.local/sol-api-reference'
ARMS = ('full','focused')
HELPERS = re.compile(r'\bfig\.(compare|probe)\s*\(')


def read(path):
    return json.loads(path.read_bytes())


def collect():
    planned = read(HERE/'plan.json')
    frozen = {c['row']['id']:c for c in read(HERE/'frozen.json')}
    for case in planned['cases']:
        ident = case['id']
        for arm in ARMS:
            record = HERE/f'{ident}--sol--{arm}.json'
            run = read(record)
            contract = frozen[ident]['contracts'][arm]
            assert run['status'] != 'running' and run['model'] == 'gpt-6.2-sol'
            assert run['prompt'] == frozen[ident]['row']['prompt']
            assert run['instructionsSha256'] == contract
            assert contract == hashlib.sha256((HERE/'contracts'/f'{contract}.txt').read_bytes()).hexdigest()
            first = run.get('firstFigure', {})
            first_image = HERE/first['path'] if first.get('path') else None
            assert first_image is None or hashlib.sha256(first_image.read_bytes()).hexdigest() == first['sha256']
            yield case, arm, record, run, first_image


def prepare():
    MASKED.mkdir(parents=True,exist_ok=True)
    key_path = MASKED/'key.json'
    key = read(key_path) if key_path.exists() else {}
    for case, _, path, _, first in collect():
        if case['id'] not in key:
            key[case['id']] = {}
        images = {p.name for p in (first,path.with_suffix('.png')) if p and p.is_file()}
        indexed = key[case['id']]
        new = sorted(images - set(indexed.values()))
        SystemRandom().shuffle(new)
        for name in new:
            indexed[f'{len(indexed)+1:02}'] = name
    key_path.write_text(json.dumps(key,indent=2)+'\n')
    for ident, images in key.items():
        for alias,name in sorted(images.items()):
            with Image.open(HERE/name) as image:
                preview = image.convert('RGB')
                preview.thumbnail((930,780))
                preview.save(MASKED/f'{ident}-{alias}.jpg',quality=94)
        print(ident, len(images))


def assess():
    key = read(HERE/'grading-key.json')
    grades = read(HERE/'masked-grades.json')
    assert {name for topic, images in key.items() for name in (f'{topic}-{a}' for a in images)} == set(grades)
    rows = []
    candidates = []
    csv_rows = []
    for case, arm, path, run, first_path in collect():
        ident = case['id']
        paths = {name:alias for alias,name in key[ident].items()}
        final_path = path.with_suffix('.png')
        if not final_path.is_file():
            final_path = None

        def grade(image, layout):
            score = grades[f'{ident}-{paths[image.name]}'] if image else [0,0,0,'No PNG rendered.']
            defects = sum(len(panel['clipped']) + panel['overlapCount'] for panel in layout.get('panels',[]))
            assert len(score) == 4 and all(x in (0,1,2) for x in score[:3])
            return dict(scores=score[:3], finding=score[3], layoutDefects=defects,
                        strict=bool(image and score[:3] == [2,2,2] and not defects))

        first = grade(first_path,run.get('firstFigure',{}).get('layout',{}))
        final = grade(final_path,run.get('layout',{}))
        completed = run['status'] == 'complete' and bool(final_path) and not run.get('exportError')
        usage = run.get('usage',{})
        programs = [c.get('program','') for c in run['commands'] if c.get('op') == 'panel']
        helpers = sorted({h for program in programs for h in HELPERS.findall(program)})
        rows.append(dict(topic=case['title'], arm=arm, first=first, final=final, complete=completed,
                         firstSeconds=round(run['firstRenderedPanelMs']/1000,3) if 'firstRenderedPanelMs' in run else None,
                         totalSeconds=round(run['elapsedMs']/1000,3), helpers=helpers,
                         firstHelpers=sorted(set(HELPERS.findall(programs[0]))) if programs else [],
                         inputTokens=usage.get('input_tokens'),outputTokens=usage.get('output_tokens'),
                         cachedTokens=usage.get('input_tokens_details',{}).get('cached_tokens'),
                         failure=run.get('error') or run.get('exportError')))
        if final_path:
            candidates.append(dict(key=case['title']+' · '+arm.title(),path=str(final_path.relative_to(ROOT))))
        csv_rows.append([HERE.name, ident, 'sol', arm, *final['scores'],
                         str(final_path.relative_to(HERE.parent)) if final_path else '', final['finding']])

    def aggregate(arm):
        arm_rows = [r for r in rows if r['arm'] == arm]
        def typical(key):
            numbers = [r[key] for r in arm_rows if r[key] is not None]
            return round(median(numbers),2) if numbers else None
        return dict(strictFirst=sum(r['first']['strict'] for r in arm_rows),
                    strictFinal=sum(r['final']['strict'] and r['complete'] for r in arm_rows),
                    complete=sum(r['complete'] for r in arm_rows),
                    helperUse=sum(bool(r['helpers']) for r in arm_rows),
                    strictHelperUse=sum(bool(r['firstHelpers']) and r['first']['strict'] for r in arm_rows),
                    medianFirstSeconds=typical('firstSeconds'), medianTotalSeconds=typical('totalSeconds'),
                    medianInputTokens=typical('inputTokens'),medianOutputTokens=typical('outputTokens'),
                    inputCoverage=sum(r['inputTokens'] is not None for r in arm_rows))

    with (HERE/'reviews.csv').open('w',newline='') as file:
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow(['batch','topic','model','condition','fidelity_0_2','evidence_0_2','legibility_0_2','png','review'])
        writer.writerows(csv_rows)
    totals = {arm:aggregate(arm) for arm in ARMS}
    pairs = []
    for baseline, candidate in zip(rows[::2], rows[1::2]):
        assert baseline['topic'] == candidate['topic']
        if baseline['firstSeconds'] is not None and candidate['firstSeconds'] is not None:
            pairs.append(round(baseline['firstSeconds']-candidate['firstSeconds'], 3))
    replays = []
    for arm in ARMS:
        source = HERE/f'stress-transform--sol--{arm}.json'
        replay = HERE/'replays'/source.name
        if replay.is_file() and replay.with_suffix('.png').is_file() and not read(replay).get('error'):
            assert read(replay)['commands'] == read(source)['commands']
            path = str(replay.with_suffix('.png').relative_to(ROOT))
            replays.append(path)
            candidates.append(dict(key=f'Stress Transformation · {arm.title()} · Math Fix',path=path))
    return dict(rows=rows,totals=totals,candidates=candidates,replays=replays,
                pairedMedianSecondsSaved=round(median(pairs),2) if pairs else None,
                decision='Keep the full reference. The focused version saved input but lost a strict pass and did not increase helper use.',
                finding='Particle filtering was the largest speed gain. Its prediction panel showed two particles branching into six. The full version kept the particle count fixed during prediction.',
                repair='Both stress figures exposed the same formula bug. Exact-command offline replays restored Greek symbols before subscripts. The live grades stay as recorded.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','measure'])
    if parser.parse_args().action == 'prepare':
        prepare()
    else:
        print(json.dumps(assess(),ensure_ascii=False,indent=2))
