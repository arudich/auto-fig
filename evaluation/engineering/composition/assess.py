"""Assess paired figure trials with the authoring condition concealed."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom
import re
from statistics import median

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def pairs(study, archive):
    folder = HERE / study
    frozen = read(folder / 'frozen.json')
    contracts=frozen['contracts']
    for case in frozen['plan']['cases']:
        for arm in case['order']:
            digest=contracts.get(case['id'],contracts)[arm]
            assert sha256((folder / 'contracts' / (digest + '.txt')).read_bytes()).hexdigest() == digest
            path = folder / f"{case['id']}--sol--{arm}.json"
            live = read(path)
            assert live['status'] != 'running' and live['model'] == 'gpt-6.2-sol'
            assert live['prompt'] == case['prompt'] and live['instructionsSha256'] == digest
            if 'rendererSha256' in frozen:
                assert live['rendererSha256'] == frozen['rendererSha256']
            if archive != study:
                record = read(HERE / archive / path.name)
                assert record['rawSha256'] == sha256(live['rawOutput'].encode()).hexdigest()
            else:
                record = live
            output = HERE / archive / path.with_suffix('.png').name
            yield case, arm, record, output if output.exists() else None


def mask(study, archive):
    folder = ROOT / '.local' / f'composition-{archive}'
    folder.mkdir(parents=True,exist_ok=True)
    key = {}
    for case, _, _, path in pairs(study, archive):
        if path:
            key.setdefault(case['id'], []).append(path.name)
    key_path = folder / 'key.json'
    if key_path.exists():
        key = read(key_path)
    else:
        for ident, names in key.items():
            SystemRandom().shuffle(names)
        key_path.write_text(json.dumps(key,indent=2)+'\n')
    for ident, names in key.items():
        for i, filename in enumerate(names, 1):
            with Image.open(HERE / archive / filename) as source:
                image = source.convert('RGB')
                image.thumbnail((1100, 920))
                image.save(folder / f'{ident}-{i:02}.jpg', quality=94)
    print(folder)


def typical(rows, field):
    values = [row[field] for row in rows if row.get(field) is not None]
    return round(median(values), 4) if values else None


def measure(study, archive):
    folder = HERE / archive
    key = read(folder / 'grading-key.json')
    grades = read(folder / 'grades.json')
    assert set(grades) == {f'{ident}-{i:02}' for ident,names in key.items() for i in range(1,len(names)+1)}
    entries, reviews = [], []
    for case, arm, record, preview in pairs(study, archive):
        usage = record.get('usage', {})
        raw = record.get('rawOutput','')
        try:
            original_spec = json.JSONDecoder().raw_decode(raw.lstrip())[0] if raw.strip() else {}
        except ValueError:
            original_spec = {}
        spec = next((c for c in record['commands'] if c['op'] == 'panel'),
                    original_spec if isinstance(original_spec,dict) else {})
        layouts = record.get('layout', {}).get('panels', [])
        defects = sum(panel['overlapCount'] + len(panel['clipped']) for panel in layouts)
        source = record.get('error') or record.get('exportError')
        code = f"{case['id']}-{key[case['id']].index(preview.name)+1:02}" if preview else None
        score = grades[code] if code else [0,0,0,'No image.']
        assert len(score) == 4 and all(type(n) is int and 0<=n<=2 for n in score[:3])
        first = record.get('firstRenderedPanelMs')
        first_text = record.get('firstTextMs')
        output_tokens=usage.get('output_tokens')
        reasoning_tokens=usage.get('output_tokens_details',{}).get('reasoning_tokens')
        status = 'complete' if preview and not source else ('partial' if preview else 'missing')
        blocks = spec.get('blocks')
        blocks = [block for block in blocks.values() if isinstance(block, dict)] if isinstance(blocks, dict) else []
        roles = spec.get('roles')
        programs = [block['program'] for block in (spec, *blocks) if isinstance(block.get('program'), str)]
        tool_use=sorted({name for program in programs for name in
                         re.findall(r'\bfig\.(space3d|compare|callout|frame|probe)\s*\(',program)})
        frame_blocks = [block for block in (spec, *blocks) if block.get('kind') == 'frames']
        gap_marks = 0
        for block in frame_blocks:
            views = block.get('frames')
            mark_lists = [block.get('base')]
            if isinstance(views, list):
                mark_lists.extend(view.get('marks') for view in views if isinstance(view, dict))
            gap_marks += sum(mark[0] == 'gap' for marks in mark_lists if isinstance(marks, list)
                             for mark in marks if isinstance(mark, list) and mark)
        gap_calls = sum(len(re.findall(r'\b\w+\.gap\s*\(', program)) for program in programs)
        entry = dict(id=case['id'], title=case['title'], family=case['family'], arm=arm,
                     kind=spec.get('kind'), blocks=[block.get('kind') for block in blocks],
                     requestedRows=spec.get('rows'),rowLayout=spec.get('layoutSummary'),
                     roles=len(roles) if isinstance(roles, dict) else 0, vectorTools=tool_use,
                     gapMarks=gap_marks, gapCalls=gap_calls,
                     vectorProgramBytes=sum(len(p.encode()) for p in programs),status=status,
                     scores=score[:3], notes=score[3], defects=defects, error=source,
                     displayable=status=='complete' and not defects,
                     strict=status=='complete' and score[:3]==[2,2,2] and not defects,
                     bytes=len(raw.encode()) if raw else None, inputTokens=usage.get('input_tokens'),
                     outputTokens=output_tokens,totalTokens=usage.get('total_tokens'),
                     cachedTokens=usage.get('input_tokens_details',{}).get('cached_tokens'),
                     reasoningTokens=reasoning_tokens,
                     nonReasoningTokens=(output_tokens-reasoning_tokens
                                         if output_tokens is not None and reasoning_tokens is not None else None),
                     firstTextSeconds=None if first_text is None or study!=archive else first_text/1000,
                     firstSeconds=None if first is None or study!=archive else first/1000,
                     textToPanelSeconds=(None if first is None or first_text is None or study!=archive
                                         else (first-first_text)/1000),
                     renderMs=record['panels'][0].get('renderMs') if record.get('panels') else None,
                     image=str(preview.relative_to(ROOT)) if preview else None)
        if any('strokeLabelRisks' in panel for panel in layouts):
            entry['geometryAdvisories'] = dict(
                strokeLabelRisks=sum(len(panel.get('strokeLabelRisks', [])) for panel in layouts),
                croppedGeometry=sum(panel.get('croppedGeometryCount', 0) for panel in layouts),
            )
        entries.append(entry)
        reviews.append([str(folder.relative_to(HERE.parent)),case['id'],'sol',arm,*score[:3],
                       str(preview.relative_to(HERE.parent)) if preview else '', source or score[3]])
    with (folder / 'reviews.csv').open('w',newline='') as file:
        writer = csv.writer(file,lineterminator='\n')
        writer.writerow(['batch','topic','model','condition','fidelity_0_2','evidence_0_2','legibility_0_2','png','review'])
        writer.writerows(reviews)
    arms = {}
    for arm in dict.fromkeys(row['arm'] for row in entries):
        rows = [row for row in entries if row['arm']==arm]
        arms[arm] = dict(attempts=len(rows), statuses=Counter(row['status'] for row in rows),
                         kinds=Counter(row['kind'] or 'unidentified' for row in rows),
                         displayable=sum(row['displayable'] for row in rows),
                         strict=sum(row['strict'] for row in rows), usageRecorded=sum(row['totalTokens'] is not None for row in rows),
                         gapFigures=sum(bool(row['gapMarks'] or row['gapCalls']) for row in rows),
                         medians={key:typical(rows,key) for key in ('bytes','inputTokens','outputTokens','totalTokens','reasoningTokens',
                                                                   'nonReasoningTokens','cachedTokens','firstTextSeconds',
                                                                   'firstSeconds','textToPanelSeconds','renderMs')})
    arm_a,arm_b=(arm['id'] for arm in read(HERE/study/'frozen.json')['plan']['arms'])
    comparisons={}
    for key in ('bytes','inputTokens','outputTokens','totalTokens','nonReasoningTokens',
                'firstSeconds','textToPanelSeconds','renderMs'):
        grouped={}
        for entry in entries:
            grouped.setdefault(entry['id'],{})[entry['arm']]=entry[key]
        matched=[(row[arm_a],row[arm_b]) for row in grouped.values()
               if row.get(arm_a) is not None and row.get(arm_b) is not None]
        differences=[b-a for a,b in matched]
        ratios=[(b-a)/a for a,b in matched if a>0]
        comparisons[key]=dict(count=len(matched),medianDifference=round(median(differences),4) if differences else None,
                              medianRelative=round(median(ratios),4) if ratios else None)
    return dict(study=study,archive=archive,arms=arms,rows=entries,comparison=dict(
        baseline=arm_a,candidate=arm_b,metrics=comparisons))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study')
    parser.add_argument('action',choices=('mask','measure'))
    parser.add_argument('--archive')
    args = parser.parse_args()
    if args.action == 'mask':
        mask(args.study, args.archive or args.study)
    else:
        result = measure(args.study, args.archive or args.study)
        print(json.dumps(result,ensure_ascii=False,indent=2))
