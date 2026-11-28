"""Reader-reported difficulties and the evidence for harness interventions."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
from evaluation.feedback.recurrence import flags

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HUMAN = HERE.parent / 'human'


def read(path):
    return json.loads(path.read_text())


@lru_cache(maxsize=128)
def comparison_followups(path, modified):
    """Read a saved export once; retain only its small feedback index in memory."""
    conversation = read(path)['conversation']
    messages = {}
    for branch in conversation['branches']:
        for turn in branch.get('turns', [])[1:]:
            key = turn.get('batch') or turn['id']
            messages[key] = turn['input']
    return conversation.get('title', 'Model comparison'), messages


def collect(human=HUMAN, config=HERE, exports=ROOT/'exports'):
    catalog = read(config / 'themes.json')
    room_annotations = read(config / 'room-annotations.json')
    notes = [json.loads(line) for line in (human / 'observations.jsonl').read_text().splitlines()]
    themes = catalog['themes']
    dimensions = {dim: key for key, row in themes.items() for dim in row['dimensions']}
    mentions = {key: [] for key in themes}
    pending = []

    def add(key, review, topic, source, quote):
        mentions[key].append(dict(review=review, topic=topic, source=source, quote=quote))

    def queue(source, topic, quote, unit=None):
        suggested = [row['label'] for row in themes.values() if re.search(row['suggest'], quote, re.I)]
        pending.append(dict(source=source, topic=topic, quote=quote, unit=unit or source, suggested=suggested))

    for row in notes:
        if row['judgment'] != 'change' or row['id'] in catalog['recaps']:
            continue
        main = catalog['overrides'].get(row['id'], dimensions.get(row['dimension']))
        if not main:
            queue(row['id'], row['topic'], row['quote'])
            continue
        keys = {main, *(k for k, ids in catalog['also'].items() if row['id'] in ids)}
        for key in keys:
            add(key, row['source'], row['topic'], row['id'], row['quote'])

    triage = read(human / 'triage.json')
    for path in sorted((human / 'transcripts').glob('*.jsonl')):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row['id'] not in triage:
                queue(row['id'], 'Conversation awaiting triage', row['text'])

    seen = {r['source'] for r in notes} | set(catalog.get('reviewedWithoutComplaint', []))
    for path in sorted((exports / 'comparison').glob('*.json')):
        topic, messages = comparison_followups(path, path.stat().st_mtime_ns)
        for source, quote in messages.items():
            if source not in seen:
                queue(source, topic, quote)
                seen.add(source)

    for path in sorted((human / 'reader-rooms').glob('*.json')):
        room = read(path)
        assisted={item['request']:item['readerText'] for e in room.get('machineEvents',[]) if e['kind']=='machine-suggestion-used'
                  for item in [json.loads(e['value'])]}
        for event in room['feedback']:
            if event['kind'] not in ('request', 'comment'):
                continue
            source = event['id']
            mirrored = re.fullmatch(r'transcript-(T\d+)-comment', source)
            if mirrored and triage.get(mirrored[1]) == 'annotated':
                continue
            if source not in room_annotations:
                quote=assisted.get(source,event['value'])
                if quote:queue(source, room['title'], quote, room['id']+'/'+event['revision'])
                continue
            for annotation in room_annotations[source]:
                a, b = annotation['span']
                if event['value'][a:b] != annotation['quote']:
                    raise ValueError('Changed reader source ' + source)
                if annotation.get('judgment','change')!='change':continue
                add(annotation['theme'], room['id'] + '/' + event['revision'], room['title'],
                    source, annotation['quote'])

    changes = read(config / 'interventions.json')
    for change in changes:
        if 'assessment' in change:
            change['trials'] = read(ROOT / change['assessment'])
            plan = read((ROOT / change['assessment']).with_name('plan.json'))
            titles = {c['id']: c.get('title', c['id']) for c in plan['cases']}
            for trial in change['trials']:
                trial['title'] = titles[trial['case']]
                rec = read(ROOT / trial['record'])
                trial.update(firstMs=rec.get('firstRenderedPanelMs'), elapsedMs=rec.get('elapsedMs'),
                             complete=rec.get('totalMs') is not None and not rec.get('error') and not rec.get('exportError'),
                             tokens=(rec.get('usage') or {}).get('total_tokens'))
        if not change['sources'] or any(not (ROOT / p).is_file() for p in change['sources']):
            raise ValueError('Missing intervention evidence: ' + change['id'])
    rows = []
    for key, items in mentions.items():
        counts = Counter(item['review'] for item in items)
        rows.append(dict(id=key, label=themes[key]['label'], mentions=len(items), reviews=len(counts),
                         repeatedWithin=sum(n > 1 for n in counts.values()), evidence=items,
                         priority=catalog['priority'].get(key, []),
                         interventions=[c['id'] for c in changes if key in c['themes']]))
    rows.sort(key=lambda r: (-r['reviews'], -r['mentions'], r['id']))
    return dict(themes=rows, interventions=changes, pending=pending, repeatFlags=flags(rows,pending,changes),
                reviews=len({m['review'] for items in mentions.values() for m in items}),
                units='A review unit is a conversation turn, Studio message, or reviewed revision in a review room. '
                      'Distinct quoted observations can recur within one unit. An observation can concern two themes. '
                      'Mirrored comments and retrospective reminders are excluded from frequency; numeric grades and approvals are separate.')



def audit_data():
    """Small, source-derived snapshot for Sol; the live page carries the full records."""
    data = collect()
    story = next(t for t in data['themes'] if t['id'] == 'story')
    return dict(reviews=data['reviews'],
                ranking=[dict(label=t['label'], reviews=t['reviews']) for t in data['themes']],
                story={key:story[key] for key in ('mentions','reviews','repeatedWithin')},
                measurement='A unit is a reader turn, a Studio message, or a review-room revision. '
                            'Counts can overlap across themes. Rates of improvement require matched opportunities.',
                evidence=[{k:c[k] for k in ('id','change','sample','result','decision')}
                          for c in data['interventions'] if c['id'] in
                          ('trace-brief','trace-critic','state-layout','snapshot-example','masked-readback','shared-computation')],
                next='Test what the opening of the figure alone establishes before revealing later evidence. Compare that first-read diagnosis with withheld reader comments.')


if __name__ == '__main__':
    print(json.dumps(collect(), ensure_ascii=False, indent=2))
