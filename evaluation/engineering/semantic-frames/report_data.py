"""Prepare measured Sol comparisons for the data-bound experiment report."""
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def observed(folder):
    return read(HERE / folder / 'assessment.json')


def comparison(waves, rates):
    pairs = [pair for wave in waves for pair in wave['pairs']]
    earlier,cached,output = rates

    def price(row):
        return (earlier*(row['inputTokens']-row['cachedTokens'])
                +cached*row['cachedTokens']+output*row['outputTokens'])/10000

    measured = [p for p in pairs if all(p[arm]['cachedTokens'] is not None for arm in ('full','compact'))]
    timed = [p for p in pairs if p['secondsSaved'] is not None]
    rows = []
    for arm in ('full','compact'):
        rows.append(dict(arm='Compact Data API' if arm=='compact' else
                         'Short Vector' if waves[0]['comparison']=='short-vector' else 'Full Reference',
                         attempts=len(pairs),complete=sum(p[arm]['status']=='complete' for p in pairs),
                         firstPasses=sum(p[arm]['first']['strict'] for p in pairs),
                         finalPasses=sum(p[arm]['final']['strict'] for p in pairs),
                         usagePairs=len(measured),medianTotalTokens=round(median(p[arm]['totalTokens'] for p in measured)),
                         medianGeneratedTokens=round(median(p[arm]['outputTokens'] for p in measured)),
                         medianCostCents=round(median(price(p[arm]) for p in measured),2),
                         medianRenderMs=round(median(p[arm]['renderMs'] for p in timed),2)))
    return dict(rows=rows,matchedTimingPairs=len(timed),
                medianPairedSecondsSaved=round(median(p['secondsSaved'] for p in timed),1),
                tokensSavedPercent=round(100*median(1-p['compact']['totalTokens']/p['full']['totalTokens']
                                                    for p in measured)),
                outputSavedPercent=round(100*median(1-p['compact']['outputTokens']/p['full']['outputTokens']
                                                    for p in measured)),
                costSavedPercent=round(100*median(1-price(p['compact'])/price(p['full']) for p in measured)),
                topics=[dict(name=p['topic'],fullSeconds=p['full']['firstSeconds'],
                             compactSeconds=p['compact']['firstSeconds'],
                             fullPass=p['full']['first']['strict'],compactPass=p['compact']['first']['strict'],
                             compactRendered=p['compact']['status']=='complete') for p in pairs])


def report_data():
    rates=read(ROOT/'evaluation/refinement/terra-quality-time/cost.json')
    price=rates['standardApiRatesPerMillion']['gpt-6.2-sol']
    candidate_specs = [
        ('Robust Invariance', 'fresh-transfer','interval-invariance--sol--compact'),
        ('Seam Carving', 'fresh-transfer','seam-carving-adjacency--sol--compact'),
        ('Hysteresis State Tracks', 'state-tracks','fan-state-track--sol--frames-preview'),
        ('Feedback Delay (Offline Replay)', 'released-replay','feedback-delay-stability--sol--compact'),
        ('Damped Step Response (Offline Replay)', 'laid-out-integration','damped-step-probes--sol--frames-preview'),
    ]
    candidates=[dict(key=key,path=str((HERE/folder/(stem+'.png')).relative_to(ROOT)))
                for key,folder,stem in candidate_specs]
    recovery=[]
    for folder in ('repaired-validation','repaired-validation-2','repaired-ablation',
                   'repaired-fresh-transfer','released-replay'):
        cases=read(HERE/folder/'grades.json')
        records=[read(p) for p in (HERE/folder).glob('*--sol--compact.json')]
        recovery.extend((r['originalStatus'],r['status'],cases[r['id']][:3]==[2,2,2])
                        for r in records)
    latest=comparison([observed('fresh-transfer'),observed('final-fresh')],price)
    latest['usesScope']='Seven unfamiliar topics in two successive batches. Cost uses all seven pairs; time uses the six pairs with both first panels.'
    return dict(initial=comparison([observed('validation'),observed('validation-2')],price),
                short=comparison([observed('ablation')],price),latest=latest,
                repaired=dict(identicalCommands=len(recovery),originalRejections=sum(a!='complete' for a,_,_ in recovery),
                              nowRender=sum(b=='complete' for _,b,_ in recovery),strict=sum(ok for _,_,ok in recovery)),
                priceNote=f"Standard API price estimate at the published {rates['rateDate']} rates. Runs used a ChatGPT plan.",
                workflow=['Sol specifies shared data and an equation','Renderer computes the marks and their values',
                          'One render places labels and draws both views'],
                decision='Keep single-pass Sol as default. Offer the data API on request and keep custom drawing available.',
                next='Test the repaired compact path across reserved complex figures before switching the default.',
                candidates=candidates)
