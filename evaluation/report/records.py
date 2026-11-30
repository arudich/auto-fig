"""Index persisted trials without equating absence of timing or review with zero."""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
ENG=ROOT/'evaluation/engineering'
OUT=Path(__file__).resolve().parent
SCORES=('fidelity_0_2','evidence_0_2','legibility_0_2')


def records():
    calibration=json.loads((ENG/'slide-calibration.json').read_text())
    answer=calibration['reader_answer']
    candidates=calibration['candidates']
    accepted={path:answer in ('Both',name) for name,path in candidates.items()
              if answer in (*candidates,'Both','Neither')}
    cache=json.loads((ENG/'cache-calibration.json').read_text())
    if cache['reader_answer'] == 'No, as a standalone slide':
        accepted[cache['candidate']]=False
    route=cache['route_review']
    accepted[route['candidate']]=route['readerSlideReady']
    qualifications={route['candidate']:route['reader_answer'],
                    cache['color_review']['candidate']:cache['color_review']['preference']}
    sampling=json.loads((ENG/'sampling-calibration.json').read_text())
    preferred=sampling['reader_answer']
    if preferred in sampling['candidates']:
        qualifications[sampling['candidates'][preferred]]='Reader preferred '+preferred+' for tracing a draw on the number line'
    threshold=json.loads((ENG/'threshold-calibration.json').read_text())
    qualifications[threshold['candidate']]=threshold['reader_answer']
    revised=threshold['revised_review']
    accepted[revised['candidate']]=revised['readerSlideReady']
    fft=json.loads((ENG/'fft-calibration.json').read_text())
    accepted[fft['candidate']]=fft['readerSlideReady']
    qualifications[fft['candidate']]=fft['reason']
    for field in ('sumReview','pairingReview','finalReview'):
        review=fft.get(field)
        if review:
            qualifications[review['candidate']]=review['reader_answer']
            if 'readerSlideReady' in review:
                accepted[review['candidate']]=review['readerSlideReady']
    rooms=ROOT/'evaluation/human/reader-rooms'
    image_decisions={}
    for file in rooms.glob('*.json'):
        room=json.loads(file.read_text())
        hashes={r['id']:r['sha'] for r in room['revisions']}
        for event in room['feedback']:
            if event['kind']=='decision':
                digest=hashes[event['revision']]
                if digest not in image_decisions or event['created']>=image_decisions[digest]['created']:
                    image_decisions[digest]=event
    reviews={}
    for file in sorted(ENG.rglob('reviews.csv')):
        with file.open() as stream:
            for r in csv.DictReader(stream):
                key=ENG/r['batch']/('--'.join(r[k] for k in ('topic','model','condition'))+'.json')
                if key in reviews:
                    raise ValueError('Duplicate review: '+str(key))
                reviews[key]=r
    rows=[]
    for root in (ROOT/'examples',ROOT/'evaluation'):
        for path in sorted(root.rglob('*.json')):
            if OUT in path.parents and path.parent != OUT/'authors':
                continue
            d=json.loads(path.read_text())
            if not isinstance(d,dict) or not isinstance(d.get('commands'),list):
                continue
            if 'model' not in d and d.get('mode')!='offline':
                continue
            rel=path.relative_to(ROOT)
            engineering=ENG in path.parents
            batch=path.parent.name
            topic=d.get('id') or d.get('topic') or (path.stem.split('--')[0] if engineering else rel.parts[1])
            replay=d.get('mode')=='offline'
            if replay and path.parent==OUT/'authors':
                original=json.loads((path.parent/d['source']).read_text())
                model=original['model']
                condition='offline replay'
            elif replay:
                original=d
                ancestry={path}
                while original.get('mode')=='offline':
                    source=ENG/original.get('sourceBatch','runs')/original['source']
                    if source in ancestry:
                        raise ValueError('Replay points back to itself: '+str(path))
                    ancestry.add(source)
                    original=json.loads(source.read_text())
                model=d.get('replayAuthor',original['model'])
                condition=d.get('replayLabel',original['condition'])
            else:
                model=d['model']
                condition=d.get('condition') or ('visual review' if d.get('previewSha256') else
                           'revision' if d.get('review') else 'style' if d.get('styleSha256') else 'text')
            model=model.replace('gpt-','')
            if engineering:
                model=model.split('-')[-1]
            first=d.get('firstRenderedPanelMs')
            complete=d.get('totalMs',d.get('elapsedMs') if d.get('reviewImage') else None)
            partial=bool(d.get('panels') or first is not None)
            state=('running' if d.get('status')=='running' else
                   'export failed' if d.get('exportError') else
                   'partial' if d.get('error') and partial else
                   'failed' if d.get('error') or d.get('status')=='failed' else
                   'complete' if complete is not None or d.get('status')=='complete' else 'unmeasured')
            if path.parent==OUT/'authors':
                topic=d['purpose']
                suffix=path.stem.rsplit('-',1)[-1]
                condition=(d.get('condition','local data update')+' '+suffix
                           if d.get('mode')=='local' else 'attempt '+suffix)
            elif not engineering and topic=='prompt' and rel.parts[0]=='examples':
                topic=rel.parts[1]
            review=reviews.get(path)
            image=ENG/review['png'] if review and review['png'] else path.with_suffix('.png')
            if 'reviewImage' in d:
                image=ROOT/d['reviewImage']
                if hashlib.sha256(image.read_bytes()).hexdigest()!=d['previewSha256']:
                    raise ValueError('The reviewer received a different PNG: '+str(rel))
            image_path=str(image.relative_to(ROOT)) if image.is_file() else None
            reader_accepted=accepted.get(image_path)
            if image_path:
                event=image_decisions.get(hashlib.sha256(image.read_bytes()).hexdigest())
                if event and event['value'] in ('slide-ready','revise'):
                    reader_accepted=event['value']=='slide-ready'
            reader_note={'readerQualification':qualifications[image_path]} if image_path in qualifications else {}
            layout_defects=sum(panel.get('overlapCount',0)+len(panel.get('clipped',[]))+len(panel.get('covered',[]))
                               for panel in d.get('layout',{}).get('panels',[]))
            layout_note=f'{layout_defects} covered, clipped or overlapping SVG labels.' if layout_defects else None
            if d.get('phase')=='drawer' and ROOT/'evaluation/refinement/runs' in path.parents:
                rows.append(dict(path=str(rel),group='chain drawing edits',topic=topic,model=d['model'].split('-')[-1],
                                 arm=path.parent.name.split('--',1)[1]+' '+path.stem,status=d['status'],
                                 first=first/1000 if first is not None else None,end=d.get('totalMs',d.get('elapsedMs',0))/1000,
                                 scores=None,image=image_path,note=d.get('error') or d['prompt'],readerSlideReady=reader_accepted))
                continue
            group='editorial planning' if d.get('phase')=='planning' else 'offline replays' if replay else 'Sol report generation' if path.parent==OUT/'authors' else batch if engineering else 'earlier trials'
            if rel.parts[:3]==('evaluation','data_reporting','runs'):
                group='data-reporting replays' if d.get('mode')=='local' else 'data-reporting drafts'
                if batch=='batch-2':
                    group='data-reporting second batch'
                if batch.startswith('batch-2-refined'):
                    group='data-reporting second batch '+batch.removeprefix('batch-2-refined-').replace('-',' ')
                if batch.startswith('refined-'):
                    group='data-reporting '+batch.removeprefix('refined-').replace('-',' ')
            if rel.parts[:3]==('evaluation','data_reporting','refinement'):
                group='data-reporting reviewer calibration' if 'reviewImage' in d else 'data-reporting library development'
                if batch.startswith('library-iteration-'):
                    condition=batch.replace('-',' ')
            if rel.parts[:3]==('evaluation','data_reporting','batch-2-refinement'):
                group='data-reporting second batch review' if 'reviewImage' in d else 'data-reporting second batch library'
                if batch in ('exact-command','compact-recode'):
                    condition=path.parent.parent.name+' '+batch.replace('-',' ')
            if rel.parts[:3]==('evaluation','data_reporting','kmeans-followup'):
                group='k-means follow-up '+rel.parts[3]
            if path.parent==OUT/'authors' and d.get('purpose')=='kmeans-ste-followup':
                group='k-means follow-up report'
            if path.parent==OUT/'authors' and d.get('purpose')=='data-figure-refinement':
                group='data-reporting study report'
            if path.parent==OUT/'authors' and d.get('purpose')=='data-story-refinement':
                group='data-reporting second batch study report'
            if path.parent==OUT/'authors' and d.get('purpose')=='reader-style-proposals':
                group='reader style proposals'
            critic_note=(d.get('review') or {}).get('observation') if 'reviewImage' in d else None
            rows.append(dict(path=str(rel),group=group,
                             topic=topic,model=model,arm=condition,status=state,first=None if first is None else first/1000,
                             end=None if complete is None else complete/1000,scores=[int(review[k]) for k in SCORES] if review else None,
                             image=image_path,
                             note=review['review'] if review else d.get('error') or d.get('exportError') or critic_note or layout_note,
                             readerSlideReady=reader_accepted,**reader_note))
    for path in sorted(ENG.glob('*/*renderer-batch.json')):
        batch=json.loads(path.read_text())
        count=batch['uniquePanels']
        rendered=batch['rendererOutcomes'].get('rendered',0)
        group={'data-figure-refinement':'data-reporting library development',
               'data-story-refinement':'data-reporting second batch library'}.get(path.parent.name,'offline replays')
        rows.append(dict(path=str(path.relative_to(ROOT)),group=group,topic='Archived Vector Panels',
                         model='local',arm='final SVG regression batch' if path.name.startswith('final-')
                         else 'local SVG regression batch',status='complete',first=None,
                         end=batch['wallSeconds'],scores=None,image=None,readerSlideReady=None,
                         note=f'{rendered} of {count} distinct first panels rendered. The batch file contains every result.'))
    for path in sorted((ENG/'composition').glob('*/checks.json')):
        batch=json.loads(path.read_text())
        count=batch['controls']
        passed=batch['statuses'].get('complete',0)
        rows.append(dict(path=str(path.relative_to(ROOT)),group='composition controls',topic='Composed Layout Geometry',
                         model='local',arm=path.parent.name,status=f'{passed}/{count} rendered',first=None,end=None,
                         scores=None,image=None,readerSlideReady=None,
                         note=f"{batch['browserScenes']} browser exports. {len(batch['browserDefects'])} label layout failures."))
    for history_path in sorted((ENG/'composition').glob('historical-*.json')):
        data=json.loads(history_path.read_text())
        regressions=data['transitions'].get('complete → failed',0)
        rows.append(dict(path=str(history_path.relative_to(ROOT)),group='offline replays',
                         topic='Archived Sol Figure Compatibility',model='local',arm=history_path.stem,
                         status='complete',first=None,end=None,scores=None,image=None,readerSlideReady=None,
                         note=f"{data['uniquePanels']} exact commands. {regressions} new render failures."))
    path=ENG/'composition/layout-intents.json'
    if path.is_file():
        data=json.loads(path.read_text())
        counts=data['statuses']
        rows.append(dict(path=str(path.relative_to(ROOT)),group='composition controls',
                         topic='Original Layout Requests',model='local',arm='compiled arrangement audit',
                         status='complete',first=None,end=None,scores=None,image=None,readerSlideReady=None,
                         note=f"{counts.get('fits',0)} fit, {counts.get('reflows',0)} reflowed, {counts.get('rejected',0)} rejected."))
    for frozen in sorted((ENG/'composition').glob('story-reader*/frozen.json')):
        reader_folder=frozen.parent
        setup=json.loads(frozen.read_text())
        for case in setup['cases']:
            path=reader_folder/(case['id']+'--pair.json')
            if not path.is_file():
                continue
            data=json.loads(path.read_text())
            expected=[item['sha256'] for item in case['cases']]
            if data['imageSha256']!=expected:
                raise ValueError('The composition reader used a different image.')
            review=data.get('review',{})
            rows.append(dict(path=str(path.relative_to(ROOT)),group='composition blind readers',
                             topic=case['id'],model='sol',arm=reader_folder.name,status=data['status'],
                             first=None,end=data.get('elapsedMs',0)/1000,scores=None,image=None,
                             comparedImages=[item['path'] for item in case['cases']],blindChoice=review.get('choice'),
                             note=review.get('reason') or data.get('error'),readerSlideReady=None))
    blind=ROOT/'evaluation/blind'
    cases={c['id']:c for c in json.loads((blind/'calibration.json').read_text())['figures']}
    history=json.loads((ROOT/'evaluation/human/comparison.json').read_text())
    cases.update({c['id']:dict(c,humanSlideReady=None) for c in history['figures']})
    for path in sorted([*(blind/'runs').glob('*.json'),*(blind/'recoveries').glob('*.json'),
                        *(blind/'historical-runs').glob('*.json')]):
        run=json.loads(path.read_text())
        case=cases[path.stem.split('--')[0]]
        if case['sha256']!=run['imageSha256']:
            raise ValueError('Reviewed PNG does not match specimen '+str(path))
        review=run.get('review',{})
        note=review.get('ambiguity') or run.get('error') or run['status']
        group='historical blind readers' if path.parent.name=='historical-runs' else 'blind readers'
        rows.append(dict(path=str(path.relative_to(ROOT)),group='blind reader replays' if run.get('mode')=='offline' else group,topic=case['name'],
                         model=run['model'].split('-')[-1],arm=case['id'],status=run['status'],
                         first=None,end=run['elapsedMs']/1000 if 'elapsedMs' in run else None,scores=None,image=case['path'],note=note,
                         reviewDurationMs=run.get('elapsedMs'),blindRatings=review.get('ratings'),
                         readerSlideReady=case['humanSlideReady']))
    grader=ROOT/'evaluation/grader'
    pair_paths=[*((blind/'pairs').glob('*.json')),*grader.glob('runs/*/*.json'),
                *grader.glob('rounds/*/judgments/*.json'),*grader.glob('*/wave-results/*.json')]
    for path in sorted(pair_paths):
        run=json.loads(path.read_text())
        group='paired blind readers'
        specimens=cases
        if path.parent.name=='wave-results':
            group='prospective readers'
            room=path.stem.rsplit('--',1)[0]
            queue=json.loads((path.parent.parent/'queue.json').read_text())
            entry=next(item for item in queue if item['room']==room)
            specimens={item['id']:dict(item,name=room) for item in entry['images']}
        elif path.parent.name=='judgments':
            group='grader refinement '+path.parent.parent.name
        elif grader in path.parents:
            group='grader '+path.parent.name
        a,b=(specimens[i] for i in run['order'])
        if run['imageSha256']!=[a['sha256'],b['sha256']]:
            raise ValueError('Paired review specimens changed')
        review=run.get('review',{})
        rows.append(dict(path=str(path.relative_to(ROOT)),group=group,topic=a['name'],
                         model=run['model'].split('-')[-1],arm='/'.join(run['order']),status=run['status'],
                         first=None,end=run['elapsedMs']/1000 if 'elapsedMs' in run else None,scores=None,
                         image=None,note=review.get('reason') or run.get('error'),readerSlideReady=None,
                         comparedImages=[a['path'],b['path']],blindChoice=review.get('choice'),
                         **({'agentReadiness':{case['id']:review['readiness'+letter] for case,letter in zip((a,b),'AB')},
                             'sharedObstacle':review['sharedObstacle'],'suggestedRepair':review['repair']}
                            if 'readinessA' in review else {})))
    for path in sorted(grader.glob('rounds/*/proposal.json')):
        proposal=json.loads(path.read_text())
        rows.append(dict(path=str(path.relative_to(ROOT)),group='grader proposals',topic='review rubric',
                         model=proposal['model'].split('-')[-1],arm='round '+path.parent.name,
                         status=proposal['status'],first=None,end=None,scores=None,image=None,
                         note=proposal.get('proposal',{}).get('change') or proposal.get('error'),readerSlideReady=None))
    for path in sorted((ROOT/'evaluation/drawer/optimizer').glob('*--*.json')):
        run=json.loads(path.read_text())
        if run.get('phase') not in ('proposal','selector'):continue
        answer=run.get('answer',{})
        rows.append(dict(path=str(path.relative_to(ROOT)),group='drawer optimizer',topic=run['phase'],
                         model=run['model'].split('-')[-1],arm=run['arm'],status=run['status'],first=None,
                         end=run['elapsedMs']/1000 if 'elapsedMs' in run else None,scores=None,image=None,
                         comparedImages=[p['path'] for p in run['images']],readerSlideReady=None,
                         note=answer.get('reason') or answer.get('prediction') or run.get('error')))
    for path in sorted((rooms/'edits').glob('*/*.json')):
        edit=json.loads(path.read_bytes())
        rows.append(dict(path=str(path.relative_to(ROOT)),group='local headline edits',topic=edit['room'],
                         model='local',arm='apply suggestion',status='complete',first=None,end=None,scores=None,
                         image=str((rooms/'images'/(edit['imageSha256']+'.png')).relative_to(ROOT)),note=edit['headline'],readerSlideReady=None))
    for path in sorted((rooms/'suggestions').glob('*/*.json')):
        audit=json.loads(path.read_bytes())
        rows.append(dict(path=str(path.relative_to(ROOT)),group='review studio suggestions',topic=audit['room'],
                         model=audit['model'].split('-')[-1],arm='visual edit',status=audit['status'],first=None,
                         end=audit['elapsedMs']/1000,scores=None,image=None,readerSlideReady=None,
                         note=audit.get('review',{}).get('instruction') or audit.get('error')))
    for path in sorted((rooms/'checks').glob('*/*.json')):
        audit=json.loads(path.read_bytes())
        rows.append(dict(path=str(path.relative_to(ROOT)),group='live headline reviews',topic=audit['room'],
                         model=audit['model'].split('-')[-1],arm='standalone title',status=audit['status'],
                         first=None,end=audit['elapsedMs']/1000,scores=None,image=None,
                         note=audit.get('review',{}).get('reason') or audit.get('error'),readerSlideReady=None))
    for path in sorted((rooms/'turns').glob('*/*.json')):
        turn=json.loads(path.read_text())
        history=json.loads((rooms/(turn['room']+'.json')).read_text())
        verdict=next((e['value'] for e in reversed(history['feedback']) if e['revision']==turn['event'] and e['kind']=='decision'),None)
        digest=turn['imageSha256']
        image=str((rooms/'images'/(digest+'.png')).relative_to(ROOT)) if digest else None
        rows.append(dict(path=str(path.relative_to(ROOT)),group='review studio revisions',topic=turn['title'],
                         arm='reader request',model=(turn['model'] or 'unknown').split('-')[-1],
                         status=turn.get('attempt',{}).get('state') or ('saved revision' if digest else 'no saved revision'),first=None,end=None,
                         scores=None,image=image,note=turn['text']+(' · '+turn['attempt']['detail'] if turn.get('attempt',{}).get('detail') and turn['attempt'].get('state')!='saved' else ''),readerSlideReady={'slide-ready':True,'revise':False}.get(verdict)))
    for path in sorted((ROOT/'evaluation/refinement/export-checks').glob('*.json')):
        d=json.loads(path.read_text())
        rows.append(dict(path=str(path.relative_to(ROOT)),group='local PNG export',topic='L-BFGS formula layout',
                         model='local',arm='output detection '+path.stem,status=d['status'],first=None,
                         end=d['elapsedMs']/1000 if 'elapsedMs' in d else None,scores=None,image=d['image'],
                         note=d.get('error') or 'All RGBA pixels match the prior local compositor output.',readerSlideReady=None))
    for path in sorted((ROOT/'evaluation/refinement/runs').glob('*/*.json')):
        d=json.loads(path.read_text())
        if d.get('phase')=='renderer-replay':
            rows.append(dict(path=str(path.relative_to(ROOT)),group='local PNG export',topic='L-BFGS formula layout',
                             model=d['model'].split('-')[-1],arm='local compositor',status=d['status'],first=None,
                             end=d.get('elapsedMs',0)/1000,scores=None,image=d.get('image'),note=d.get('error') or
                             'Offline replay of edit 1 from identical commands. Elapsed includes browser PNG export.',readerSlideReady=None))
            continue
        if d.get('phase')!='critic' and not path.stem.startswith('comparison'):continue
        topic,arm=path.parent.name.split('--',1)
        r=d.get('review',{})
        pair={}
        if path.stem.startswith('comparison'):
            chain=json.loads((path.parent/'chain.json').read_text())
            images={s['sha']:s['image'] for s in chain['stages']}
            pair=dict(comparedImages=[images[sha] for sha in d['imageSha256']],blindChoice=r.get('choice'))
        rows.append(dict(path=str(path.relative_to(ROOT)),group='chain critiques' if d.get('phase')=='critic' else 'chain endpoint comparisons',
                         topic=topic,model=d['model'].split('-')[-1],arm=arm+' '+path.stem,status=d['status'],
                         first=None,end=d['elapsedMs']/1000 if 'elapsedMs' in d else None,scores=None,image=d.get('image'),
                         note=d.get('error') or r.get('observation') or r.get('reason'),readerSlideReady=None,**pair))
    return rows


def atlas_pages(rows):
    """Each source file appears exactly once. Page comparisons share time scales."""
    pages=[]
    manifest=OUT/'observations.json'
    prior=json.loads(manifest.read_text()) if manifest.exists() else []
    keys={r['path']:r['key'] for r in prior}
    next_id=max((int(key[1:]) for key in keys.values()),default=0)+1
    for r in rows:
        if r['path'] not in keys:
            keys[r['path']]=f'R{next_id:03}'
            next_id+=1
    for group in dict.fromkeys(r['group'] for r in rows):
        subset=sorted((r for r in rows if r['group']==group),key=lambda r:(r['topic'],r['model'],r['arm'],r['path']))
        offline=group=='offline replays'
        maximum=max((v for r in rows if (r['group']=='offline replays')==offline
                     for v in (r['first'],r['end']) if v is not None),default=1)
        quantum=.05 if offline else 5
        axis_max=round(max(1,math.ceil(maximum/quantum))*quantum,4)
        for i in range(0,len(subset),10):
            chunk=subset[i:i+10]
            data=dict(group=group,maxSeconds=axis_max,rows=[])
            for r in chunk:
                data['rows'].append(dict(key=keys[r['path']],**{k:r[k] for k in ('topic','model','arm','status','first','end','scores')}))
            pages.append((data,chunk))
    return pages
