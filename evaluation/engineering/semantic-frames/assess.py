"""Blind first/final figure grading and paired usage accounting."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom
from statistics import median

from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def cells(stage):
    plan=read(HERE/(stage+'.json'))
    folder=HERE/stage
    frozen={row['row']['id']:row for row in read(folder/'frozen.json')}
    for case in plan['cases']:
        row=frozen[case['id']]
        for arm in plan.get('arms',['compact']):
            path=folder/f"{case['id']}--sol--{arm}.json"
            record=read(path)
            assert record['status']!='running' and record['model']=='gpt-6.2-sol'
            digest=row['contracts'][arm]
            assert sha256((folder/'contracts'/(digest+'.txt')).read_bytes()).hexdigest()==digest
            assert record['prompt']==row['row']['prompt'] and record['instructionsSha256']==digest
            file=record.get('firstFigure',{}).get('path')
            first=folder/file if file else None
            if first:
                assert sha256(first.read_bytes()).hexdigest()==record['firstFigure']['sha256']
            final=path.with_suffix('.png')
            yield case,arm,record,first,final if final.exists() else None


def prepare(stage):
    folder=ROOT/'.local'/f'semantic-frames-{stage}'
    folder.mkdir(parents=True,exist_ok=True)
    key_file=folder/'key.json'
    key=read(key_file) if key_file.exists() else {}
    found={}
    for case,_,_,first,final in cells(stage):
        found.setdefault(case['id'],set()).update(p.name for p in (first,final) if p)
    for ident,paths in found.items():
        already=key.setdefault(ident,{})
        new=sorted(paths-set(already.values()))
        SystemRandom().shuffle(new)
        for value in new:
            already[f'{len(already)+1:02}']=value
        for alias,file in already.items():
            with Image.open(HERE/stage/file) as source:
                image=source.convert('RGB')
                image.thumbnail((955,815))
                image.save(folder/f'{ident}-{alias}.jpg',quality=92)
        print(ident,len(paths))
    key_file.write_text(json.dumps(key,indent=2)+'\n')


def layout_defects(layout):
    return sum(len(p['clipped'])+p['overlapCount'] for p in layout.get('panels',[]))


def measure(stage):
    folder=HERE/stage
    key=read(folder/'grading-key.json')
    grades=read(folder/'grades.json')
    assert set(grades)=={ident+'-'+alias for ident,files in key.items() for alias in files}
    entries=[]
    figures=[]
    review_rows=[]
    for case,arm,d,first,final in cells(stage):
        ident=case['id']
        names={file:alias for alias,file in key[ident].items()}
        def grade(path,layout):
            row=grades[ident+'-'+names[path.name]] if path else [0,0,0,d.get('error') or d.get('exportError') or 'No image.']
            assert len(row)==4 and all(type(x)==int and 0<=x<=2 for x in row[:3])
            return dict(scores=row[:3],note=row[3],defects=layout_defects(layout),
                        strict=bool(path and row[:3]==[2,2,2] and not layout_defects(layout)))
        before=grade(first,d.get('firstFigure',{}).get('layout',{}))
        after=grade(final,d.get('layout',{}))
        u=d.get('usage',{})
        entry=dict(id=ident,topic=case.get('title',ident),arm=arm,first=before,final=after,
                   status='complete' if final and d['status']=='complete' and not d.get('exportError') else 'partial' if first else 'missing',
                   kind=d.get('firstFigure',{}).get('id') and next(c['kind'] for c in d['commands'] if c['op']=='panel'),
                   firstSeconds=d['firstRenderedPanelMs']/1000 if 'firstRenderedPanelMs' in d else None,
                   firstTextSeconds=d['firstTextMs']/1000 if 'firstTextMs' in d else None,
                   totalSeconds=d['elapsedMs']/1000, inputTokens=u.get('input_tokens'),
                   outputTokens=u.get('output_tokens'),totalTokens=u.get('total_tokens'),
                   commandBytes=len(d.get('rawOutput','').encode()),
                   reasoningTokens=u.get('output_tokens_details',{}).get('reasoning_tokens'),
                   cachedTokens=u.get('input_tokens_details',{}).get('cached_tokens') if u else None,
                   renderMs=d['panels'][0].get('renderMs') if d.get('panels') else None)
        entries.append(entry)
        if first:
            figures.append(dict(key=f"{entry['topic']} · {arm.title()}",path=str(first.relative_to(ROOT))))
        review_rows.append([str(folder.relative_to(HERE.parent)),ident,'sol',arm,*after['scores'],
                            str(final.relative_to(HERE.parent)) if final else '',after['note']])
    with (folder/'reviews.csv').open('w',newline='') as file:
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow(['batch','topic','model','condition','fidelity_0_2','evidence_0_2','legibility_0_2','png','review'])
        writer.writerows(review_rows)

    def typical(data,key):
        available=[row[key] for row in data if row[key] is not None]
        return round(median(available),3) if available else None
    by_arm={}
    for arm in dict.fromkeys(x['arm'] for x in entries):
        arm_rows=[row for row in entries if row['arm']==arm]
        by_arm[arm]=dict(attempts=len(arm_rows),outcomes=Counter(r['status'] for r in arm_rows),
                         firstStrict=sum(r['first']['strict'] for r in arm_rows),
                         finalStrict=sum(r['final']['strict'] and r['status']=='complete' for r in arm_rows),
                         nativeFrames=sum(r['kind']=='frames' for r in arm_rows),
                         medianFirstSeconds=typical(arm_rows,'firstSeconds'),
                         medianInputTokens=typical(arm_rows,'inputTokens'),
                         medianOutputTokens=typical(arm_rows,'outputTokens'),
                         medianTotalTokens=typical(arm_rows,'totalTokens'),
                         medianReasoningTokens=typical(arm_rows,'reasoningTokens'),
                         medianRenderMs=typical(arm_rows,'renderMs'),
                         usageRecorded=sum(r['totalTokens'] is not None for r in arm_rows))
    comparison=next((arm for arm in by_arm if arm!='compact'),'full')
    full={r['id']:r for r in entries if r['arm']==comparison}
    pairs=[]
    for small in [r for r in entries if r['arm']=='compact' and r['id'] in full]:
        large=full[small['id']]
        pairs.append(dict(topic=small['topic'],full=large,compact=small,
                          secondsSaved=round(large['firstSeconds']-small['firstSeconds'],3)
                          if large['firstSeconds'] is not None and small['firstSeconds'] is not None else None))
    def paired_change(field):
        matched=[p for p in pairs if all(p[arm][field] for arm in ('full','compact'))]
        return len(matched),typical([{'fraction':1-p['compact'][field]/p['full'][field]} for p in matched],'fraction')
    matched,token_reduction=paired_change('totalTokens')
    _,output_reduction=paired_change('outputTokens')
    return dict(arms=by_arm,pairs=pairs,rows=entries,pairedMedianSavings=typical(pairs,'secondsSaved'),
                comparison=comparison,matchedUsagePairs=matched,pairedMedianTokenReduction=token_reduction,
                pairedMedianOutputReduction=output_reduction,pairedMedianByteReduction=paired_change('commandBytes')[1],
                candidates=figures)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['development','validation','validation-2','ablation','integration','fresh-transfer','state-tracks','final-fresh','shared-tracks-transfer'])
    parser.add_argument('action',choices=['prepare','measure'])
    args=parser.parse_args()
    if args.action=='prepare':
        prepare(args.stage)
    else:
        print(json.dumps(measure(args.stage),ensure_ascii=False,indent=2))
