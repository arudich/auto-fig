"""Reprice the matched study's saved usage at the 2026-11-28 Standard rates."""
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# USD per million tokens in input, cached input, and output order.
RATES = {'gpt-6.1-terra': (1, .05, 5), 'gpt-6.2-sol': (2, .1, 10),
         'gpt-6-luna': (.1, .01, .5)}
ARMS = [('terra', 'none', 'Terra Once'), ('terra', 'terra', 'Terra Self-Review'),
        ('sol', 'none', 'Sol Once'), ('sol', 'luna', 'Sol With Luna Review'),
        ('luna', 'luna', 'Luna Self-Review')]


def read(path):
    return json.loads(path.read_text())


def stage(name, path):
    record = read(ROOT / path)
    row = dict(stage=name, path=path, model=record['model'])
    usage = record.get('usage')
    if not usage:
        return row
    input_tokens, output = usage['input_tokens'], usage['output_tokens']
    cached = usage['input_tokens_details']['cached_tokens']
    reasoning = usage['output_tokens_details']['reasoning_tokens']
    if (not 0 <= cached <= input_tokens <= 272_000 or
            not 0 <= reasoning <= output or
            input_tokens + output != usage['total_tokens'] or
            usage['input_tokens_details'].get('cache_write_tokens')):
        raise ValueError(f'Unsupported usage for the short-context rate card in {path}')
    uncached_rate, cached_rate, output_rate = RATES[record['model']]
    return dict(row, input=input_tokens, cached=cached, output=output, reasoning=reasoning,
                apiUsd=((input_tokens-cached)*uncached_rate+cached*cached_rate+output*output_rate)/1e6,
                uncachedApiUsd=(input_tokens*uncached_rate+output*output_rate)/1e6)


def attempts(workflow):
    rows = [stage('Draft', workflow['seed']['path'])]
    if workflow.get('review'):
        rows.append(stage('Review', workflow['review']))
    if workflow.get('edit'):
        rows.append(stage('Redraw', workflow['edit']['path']))
    return dict(topic=workflow['topic'], polished=workflow['final']['polished'], attempts=rows)


def summarize(name, workflows):
    cases = [attempts(w) for w in workflows]
    stages = [s for c in cases for s in c['attempts']]
    missing = [s['path'] for s in stages if 'apiUsd' not in s]
    polished = sum(c['polished'] for c in cases)
    summary = dict(workflow=name, prompts=len(cases), requests=len(stages),
                   usable=sum(w['final']['usable'] for w in workflows), polished=polished,
                   medianTotalSeconds=round(median(w['spentMs'] for w in workflows)/1000, 1),
                   missingUsage=missing, cases=cases)
    if missing:
        return summary
    totals = {k: sum(s[k] for s in stages) for k in ('input', 'cached', 'output', 'reasoning',
                                                    'apiUsd', 'uncachedApiUsd')}
    api_usd = totals['apiUsd']
    return dict(summary, tokens={k: totals[k] for k in ('input', 'cached', 'output', 'reasoning')},
                batchApiUsd=round(api_usd, 8), apiUsdPerPrompt=round(api_usd/len(cases), 8),
                apiUsdPerPolished=round(api_usd/polished, 8) if polished else None,
                uncachedApiUsdPerPrompt=round(totals['uncachedApiUsd']/len(cases), 8),
                creditsPerPolished=round(25*api_usd/polished, 6) if polished else None,
                meanTokens=round((totals['input']+totals['output'])/len(cases)))


def report():
    workflows = read(HERE/'assessment.json')['workflows']
    workflows += read(HERE.parent/'quality-time'/'assessment.json')['workflows']
    arms = [summarize(name, [w for w in workflows if (w['drawer'], w['critic']) == (drawer, critic)])
            for drawer, critic, name in ARMS]
    if len({frozenset(c['topic'] for c in arm['cases']) for arm in arms}) != 1:
        raise ValueError('Compare workflows on the same prompts.')
    return dict(rateDate='2026-11-28', standardApiRatesPerMillion=RATES, sources=[
        'https://developers.openai.com/api/docs/models/gpt-6.1-terra',
        'https://developers.openai.com/api/docs/models/gpt-6.2-sol',
        'https://learn.chatgpt.com/docs/pricing?codex-pricing-plans=individual',
    ], scope='Four matched development prompts. Polished uses the engineering grades.',
        billing='Standard API prices applied to saved token counts. Runs used a ChatGPT plan.',
        unit='Cost per polished figure divides all spend, including misses, by the polished count.',
        decision='Use Sol for polish-first drawing. Use Terra for quick drafts.',
        nextExperiment='Compare first-pass polish on unseen topics before setting a production default.',
        workflows=arms)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
