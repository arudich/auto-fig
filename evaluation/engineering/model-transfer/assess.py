"""Bind masked drawing scores and fixed-image reviewer checks to the frozen matrix."""
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import median
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from batch_metrics import outcome
from batch import MODELS, result_path


def read(path):
    return json.loads(path.read_bytes())


def collect_draws(folder):
    schedule = read(folder / 'schedule.json')
    plan = read(folder / 'plan.json')
    if schedule['plan'] != plan:
        raise ValueError('Plan changed after scheduling')
    with (folder / 'reviews.csv').open() as stream:
        grades = {(r['topic'], r['model'], r['condition']):r for r in csv.DictReader(stream)}
    drawing = {}
    unstarted = []
    for cell in schedule['cells']:
        topic, model, arm = cell['row']['id'], cell['model'], cell['condition']
        source = result_path(folder, cell)
        if not source.exists():
            unstarted.append([topic,model,arm])
            continue
        raw = read(source)
        assert raw['prompt'] == cell['row']['prompt']
        assert (raw['model'],raw['condition']) == (MODELS[model],arm)
        contract = (folder/'contracts'/(raw['instructionsSha256'] + '.txt')).read_bytes()
        assert sha256(contract).hexdigest() == raw['instructionsSha256'] == cell['instructionsSha256']
        r = outcome(source.relative_to(ROOT))
        assert r['state'] != 'running'
        r['model'] = model
        grade = grades.get((topic,model,arm))
        if grade:
            score = [int(grade[k]) for k in ('fidelity_0_2','evidence_0_2','legibility_0_2')]
            r.update(scores=score, finding=grade['review'],
                     visualPass=score[:2] == [2,2] and score[2] >= 1,
                     strictPass=r['state']=='complete' and score[:2] == [2,2] and score[2] >= 1)
        drawing[topic,model,arm] = r
    titles = {c['row']['id']: c['row']['title'] for c in schedule['cells']}
    return plan, drawing, unstarted, titles


def paired_scores(plan, drawing, titles, models):
    pairs = []

    def short(r):
        if not r:
            return dict(state='unstarted',scores=None,visualPass=None,strictPass=None,firstSeconds=None)
        return dict(state=r['state'],scores=r.get('scores'),visualPass=r.get('visualPass'),strictPass=r.get('strictPass'),
                    firstSeconds=round(r['firstMs']/1000,1) if r['firstMs'] is not None else None)
    aggregates = {}
    for topic in plan['comparisons']:
        row = dict(topic=titles[topic],models={})
        for model in models:
            observed = [drawing.get((topic,model,arm)) for arm in ('earlier','current')]
            row['models'][model] = {arm:short(r) for arm,r in zip(('earlier','current'),observed)}
        pairs.append(row)
    for model in models:
        a = [p['models'][model] for p in pairs]
        totals = {}
        for arm in ('earlier','current'):
            b = [p[arm] for p in a]
            times = [p['firstSeconds'] for p in b if p['firstSeconds'] is not None]
            totals[arm] = dict(attempted=sum(p['state']!='unstarted' for p in b),
                               graded=sum(p['scores'] is not None for p in b),
                               visible=sum(p['visualPass'] is True for p in b),
                               strict=sum(p['strictPass'] is True for p in b),
                               complete=sum(p['state']=='complete' for p in b),
                               legibilityPoints=sum(p['scores'][2] for p in b if p['scores'] is not None),
                               medianFirstSeconds=round(median(times),1) if times else None)
        for check in ('visualPass','strictPass'):
            totals[check+'Pairs'] = dict(gain=sum(p['earlier'][check] is False and p['current'][check] is True for p in a),
                                         loss=sum(p['earlier'][check] is True and p['current'][check] is False for p in a))
        aggregates[model] = totals

    return pairs, aggregates


def critic_scores():
    critic_plan = read(HERE/'critic-plan.json')
    critic_grades = read(HERE/'critic-grades.json')
    rubric = (HERE/'critic-contract.txt').read_text()
    reviewer_rows = []
    for case in critic_plan['cases']:
        source = ROOT / case['image']
        assert sha256(source.read_bytes()).hexdigest() == case['sha256']
        from evaluation.refinement.chains import pixels_only
        transmitted = sha256(pixels_only(source.read_bytes())).hexdigest()
        for model in ('luna','sol'):
            for arm in ('ordinary','focused'):
                dest = ROOT/'evaluation/refinement/runs'/f"{case['id']}--transfer-review-{model}-{arm}"/'critic-attempt-1.json'
                if not dest.exists():
                    continue
                r = read(dest)
                assert r['imageSha256'] == case['sha256'] and r['sentPngSha256'] == transmitted
                assert r['instructions'] == rubric and r['model'] == MODELS[model]
                focus = case['focus'] if arm=='focused' else ''
                assert json.loads(r['prompt']) == dict(originalQuestion=case['topic'],readerRequest=focus)
                grade = critic_grades[case['id']][model][arm]
                assert r['status']=='complete' or not grade['target']
                reviewer_rows.append(dict(topic=case['title'],model=model,arm=arm,status=r['status'],
                    **grade,source=str(dest.relative_to(ROOT))))
    model_reviews = {}
    for model in ('luna','sol'):
        model_reviews[model] = {arm:dict(targets=sum(r['target'] for r in reviewer_rows if r['model']==model and r['arm']==arm),
                                       falseClaims=sum(r['falseClaim'] for r in reviewer_rows if r['model']==model and r['arm']==arm),
                                       attempts=sum(r['model']==model and r['arm']==arm for r in reviewer_rows))
                               for arm in ('ordinary','focused')}
    return model_reviews, reviewer_rows


def compare():
    plan, drawing, unstarted, titles = collect_draws(HERE)
    pairs, aggregates = paired_scores(plan, drawing, titles, ('luna','sol'))
    model_reviews, reviewer_rows = critic_scores()
    validation = HERE.parent / 'sol-validation'
    vp, vd, vu, vt = collect_draws(validation)
    validation_pairs, validation_totals = paired_scores(vp, vd, vt, ('sol',))
    sol = validation_totals['sol']
    earlier, current = sol['earlier'], sol['current']
    scored = [p['models']['sol'] for p in validation_pairs if all(t['scores'] for t in p['models']['sol'].values())]
    cleaner = sum(p['earlier']['scores'][2] > p['current']['scores'][2] for p in scored)
    less_clean = sum(p['earlier']['scores'][2] < p['current']['scores'][2] for p in scored)
    faster = earlier['medianFirstSeconds'] is not None and current['medianFirstSeconds'] is not None and earlier['medianFirstSeconds'] < current['medianFirstSeconds']
    gate = not vu and len(scored) == len(validation_pairs) and earlier['strict'] >= current['strict'] and (cleaner>less_clean or faster)
    fresh_luna = [r for (topic,model,arm),r in drawing.items() if model=='luna' and arm=='current']
    staged = read(HERE/'coverage-snapshot.json')
    return dict(crossModel=True,study=str(HERE.relative_to(ROOT)),pairs=pairs,totals=aggregates,
                scope=dict(bank=staged,developmentBatch=dict(attempted=len(fresh_luna),
                    **dict(Counter(r['state'] for r in fresh_luna))),wallSeconds=read(HERE/'batch.json')['wallSeconds']),
                validation=dict(pairs=validation_pairs,totals=sol,earlierCleaner=cleaner,currentCleaner=less_clean,gate=gate),
                critics=model_reviews,criticDetails=reviewer_rows,unstarted=unstarted,
                outcomes=list(drawing.values()),validationOutcomes=list(vd.values()), **read(HERE/'decision.json'))


if __name__=='__main__':
    print(json.dumps(compare(),ensure_ascii=False,indent=2))
