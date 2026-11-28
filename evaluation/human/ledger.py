"""Verify source quotations and publish the human review timeline and blind comparison."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def read(path):
    return json.loads(path.read_text())

def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

def link(path):
    return os.path.relpath(path,HERE).replace(' ','%20')

def history_results():
    study=read(HERE/'comparison.json')
    outcomes={}
    for model in ('luna','terra','sol'):
        outcomes[model]={}
        for family,preferred in study['preferred'].items():
            scores={}
            for case in (c for c in study['figures'] if c['family']==family):
                path=HERE.parent/'blind/historical-runs'/f"{case['id']}--{model}.json"
                run=read(path)
                if (run['imageSha256'],run['rubricSha256'])!=(case['sha256'],study['rubricSha256']):
                    raise ValueError('Changed blind calibration evidence')
                if run['status']=='complete':
                    scores[case['id']]=sum(d['score'] for d in run['review']['ratings'].values())
            result='incomplete'
            if len(scores)==2:
                other=next(k for k in scores if k!=preferred)
                difference=scores[preferred]-scores[other]
                result='matches' if difference>0 else 'reversed' if difference<0 else 'tie'
            outcomes[model][family]=dict(scores=scores,result=result)
    return outcomes

def publish():
    transcripts={r['id']:r for p in (HERE/'transcripts').glob('*.jsonl') for r in lines(p)}
    studio={p.name:read(p) for p in (HERE/'studio').glob('*.json')}
    messages={m['id']:m for d in studio.values() for m in d['messages']}
    raw={**transcripts,**messages}
    annotations=lines(HERE/'observations.jsonl')
    evidence=read(HERE/'evidence.json')
    for item in evidence.values():
        if sha256((ROOT/item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Historical image changed: '+item['path'])
    by_topic=defaultdict(lambda:defaultdict(list))
    seen=set()
    for note in annotations:
        if note['id'] in seen:raise ValueError('Duplicate observation '+note['id'])
        seen.add(note['id'])
        if note.get('span'):
            start,end=note['span']
            if raw[note['source']]['text'][start:end]!=note['quote']:
                raise ValueError('Quotation mismatch: '+note['id'])
        else:
            if not any(b.get('preferredTurn')==note['source'] and b['model']==note['model'] for b in studio[note['studioFile']]['branches']):
                raise ValueError('Unverified preference '+note['id'])
        for key in note['images']:
            if key not in evidence:raise ValueError('Unknown image '+key)
        by_topic[note['topic']][note['source']].append(note)
    triage=read(HERE/'triage.json')
    pending=sorted(set(transcripts)-set(triage))
    if {k for k,v in triage.items() if v=='annotated'}!={r['source'] for r in annotations if r['source'] in transcripts}:
        raise ValueError('Review triage and annotations disagree')
    pairs=read(HERE/'comparisons.json')
    for pair in pairs:
        if any(k not in evidence for k in [pair['earlier'],pair['later']]) or pair['source'] not in transcripts:
            raise ValueError('Missing comparison evidence')
    judged_turns=sum(v=='annotated' for v in triage.values())
    snapshot=dict(conversationTurns=len(transcripts),annotatedConversationTurns=judged_turns,
                  studioMessages=len(messages),studioFollowups=sum(any(t['previousTurn'] for t in m['targets']) for m in messages.values()),
                  preferredBranchSelections=sum(bool(b.get('preferredTurn')) for d in studio.values() for b in d['branches']),
                  observations=len(annotations),imageReferences=len(evidence),historicPreviews=sum(v['kind'].startswith('historical') for v in evidence.values()),
                  comparisonEdges=len(pairs),untriaged=pending,topics={topic:sum(map(len,rs.values())) for topic,rs in by_topic.items()},
                  historicalModelComparisons=history_results())
    pilot=read(HERE.parent/'blind/results.json')['single']
    combined={}
    for model,additional in snapshot['historicalModelComparisons'].items():
        ranks=Counter(row['result'] for row in additional.values())
        for row in pilot[model]['ranking'].values():
            ranks['matches' if row['result']=='agrees' else row['result']]+=1
        combined[model]={key:ranks[key] for key in ('matches','tie','reversed')}
    snapshot['bothRetrospectiveSamples']=combined
    (HERE/'summary.json').write_text(json.dumps(snapshot,indent=2,ensure_ascii=False)+'\n')
    text=['# Human Figure Reviews','',
          f"{judged_turns} annotated conversation turns, {snapshot['studioFollowups']} additional Studio follow-ups and {snapshot['preferredBranchSelections']} marked branch preferences. Each observation links an editorial interpretation to the original words or selection event. An approval applies to the version and scope the reader actually judged.",'',
          '[Historical comparisons](comparisons.json) · [Human observations](observations.jsonl) · [Image provenance](evidence.json) · [Blind-review results](summary.json) · [Original conversation](transcripts/) · [Studio histories](studio/) · [Recording the next review](MAINTENANCE.md)','',
          'The archived images include full historical previews, detail crops and immutable calibration specimens. Multiple previews may depict stages of the same figure. For the four new revision pairs, all models saw each preview separately with the original frozen rubric. Preview dimensions vary by revision.','',
          '| New comparison | Luna | Terra | Sol |','|---|---|---|---|']
    results=snapshot['historicalModelComparisons']
    for family,row in results['sol'].items():
        ids=list(row['scores'])
        links=' → '.join(f"[{i}]({link(ROOT/evidence[i]['path'])})" for i in ids)
        text.append(f"| {family} · {links} | "+' | '.join(results[m][family]['result'] for m in results)+' |')
    text+=['','Across the initial and additional samples, each model reviewed 16 images from eight pairs. '+
           ' · '.join(f"{model.title()} matched {counts['matches']}/8, tied {counts['tie']}, reversed {counts['reversed']}"
                      for model,counts in combined.items())+'. The comparison uses preference direction, including the inverse-sampling preference.','',
           '## Review timeline','', 'Open a review to read the complete original turn. Signal names and summaries are editorial annotations. A preference for a revision is a different judgment from accepting a slide as-is.','']
    for topic,items in by_topic.items():
        text+=['### '+topic,'']
        for source,notes in items.items():
            imgs=dict.fromkeys(i for note in notes for i in note['images'])
            links=' · '.join(f"[{key} {evidence[key]['kind']}]({link(ROOT/evidence[key]['path'])})" for key in imgs)
            if notes[0].get('studioFile'):links+=f" [Studio history](studio/{notes[0]['studioFile']})"
            text += [('**'+source+'** '+links).rstrip(),'']
            for note in notes:
                text.append('- '+note['judgment'].capitalize()+' · '+note['dimension']+' — '+note['interpretation'])
            if source in raw:
                text+=['','<details><summary>Original words</summary>','',raw[source]['text'],'','</details>']
            text.append('')
    if pending:text.extend(['Pending editorial triage: '+', '.join(pending),''])
    (HERE/'README.md').write_text('\n'.join(text).rstrip()+'\n')
    return snapshot

if __name__=='__main__':
    print(json.dumps(publish(),ensure_ascii=False,indent=2))
