"""Ask Sol to author a data-bound figure using the production drawing harness."""
import argparse
import base64
import hashlib
import json
import sys
from statistics import median
import time

from records import ENG,OUT,ROOT,atlas_pages,records
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ENG))
from export_trial import export
from harness import for_turn,input_context
from pilot import deadline
from providers import stream_http
from trial import measure

MODEL='gpt-6.2-sol'
REQUESTS={
 'handoff': """Make a slide for the project owner. Headline in plain language about producing slide-ready figures faster. The purpose of this checkpoint is one reader decision. In the upper third visually compare time to first drawing with a shared-scale pair of BARS for the four development prompts. Name the two approaches in ordinary language: model selects a drawing tool / model supplies data to a fixed tool. Label bars with median seconds and figures passing review as fractions. Show the bank coverage from the supplied counts. One short line about the first transfer: each passed one of two; broad rollout stays experimental. A compact line about the latest result: storing values beside nodes made a new buffer appear too early, corrected on replay. No tables, jargon ('payload', 'strict', 'postfix'), slogans, repeated instructions, or long subtitle. Total report copy excluding original pictures at most ~95 words.
Give the biggest area to the two actual figures from one identical Luna command. Original and Close-ups both earned full technical marks. Ask just once which is ready to present without narration. Give choices Original / Close-ups / Both / Neither. One concise line for next actions: accepted examples anchor testing on new subjects; if neither passes, revise the explanation before scaling. Technical grading belongs to the team. Add evidenceSlots to the panel command (sibling of program) with two entries {key,x,y,width,height} in 1000-wide panel coordinates. Keys match data.examples[].key. We embed the archived PNGs after the marks. Leave both windows empty and place labels outside; each should be at least 460 wide. No semicolon in the headline. You own the visual design.""",
 'latency': """Explain where time went on the four matched Luna development prompts with the full catalog versus the data payload. Draw a per-task paired timeline with true segment lengths on a common axis in seconds. Distinguish waiting until first model text, receiving the rest of the first command, and local rendering. The render segment may be subpixel; use a readable numeric label in ms or a small separate aligned column. These are observed server-side intervals; provider-internal thinking time is unknown. Highlight one comparison that helps the reader understand which delay changed, including any counterexample in the data. Make it self-contained and succinct. Clean completion describes the whole stream; time is to the first panel only. Do not use output tokens as a proxy for first-panel token count.""",
 'selection': """Make a standalone experiment figure comparing three ways to draw: full catalog, retrieved shortlist and data-only payload. Show strict successes as counts out of all requests, and median seconds to the first rendered panel alongside how many panels are timed. Compare the four matched development prompts separately from the two new transfer prompts. The selection teams all use Luna. The payload combines a new contract and a constructive sampler; do not attribute the effect to either alone. The transfer gate requires both new payload drawings to pass. Make clear why the transfer results matter. Distinguish no image, partial and complete. If space permits, use at most one short sentence on parser recovery (a separate offline experiment). Do not imply the available-time median for a single survivor describes all attempts. The drawing width is 1000 units; keep all labels inside it and prefer generous margins.""",
'atlas': """Design one reusable, publication-quality visual ledger for up to ten evaluations per page. Show first rendered panel and successful stream completion on a common time axis in seconds, outcome including failures, and the three review dimensions (fidelity, evidence, readability, each 0–2). Preserve every input row and draw its short key as a distinct text mark. Make missing measurements and unreviewed rows visibly different from zero. Display task, model and condition. data.group distinguishes offline replay from live measurements. data.maxSeconds is a fixed axis maximum across the matching pages. Use sufficiently large text and avoid overlap including long labels like 'particle-trajectory' or 'conservation-flux'. The supplied sample is just one page. Your template must work with 1–10 rows and varying labels and values. Choose a neutral reusable headline and title.""",
'history': """What did the engineering experiments actually teach us? Design a standalone quantitative figure contrasting the two repeated before/after latency pairs and the four matched early instruction variants. Show every repeat of the two speed comparisons. Make clear that fast first marks and successful finished drawings are different. The repeated revised SVD acquired extra panels then failed. On the four-task comparison preserve failed attempts and distinguish fidelity, evidence and readability. Summed scores each out of 8 (four tasks x 2), clean counts out of 4. No folding the unmatched tasks into a cross-model ranking. Select a visual structure the evidence deserves.""",
'comparison': """Design a stand-alone paired experiment figure. Each prompt received one Luna request with each contract. Explain where the guide won or lost on strict success (complete, fidelity=2, evidence=2, legibility>=1). Show paired first-panel times including unavailable first panels, quality scores or their totals, task identities and development versus held-out split. Use actual data for every mark. Choose your own visual structure. Show the reader why aggregate speed alone would conceal failures. The first time measures server-side rendering.""",
}
def draw(name,data,attempt,feedback=''):
    dest=OUT/'authors'
    dest.mkdir(exist_ok=True)
    file=dest/(name+'-'+str(attempt)+'.json')
    if file.exists():
        raise ValueError('This report attempt already exists. Use its saved commands or choose a new attempt.')
    task=REQUESTS[name]+''' Return exactly one complete vector panel using the standard Auto Fig drawing API.
The local renderer binds the supplied JSON object as the JavaScript variable data. Read numbers and labels directly from data. Do not emit a copy, hardcode observed values, or declare data. Use fig.text or other supported marks. The outer plate supplies headline and title. All graphic design and drawing code are yours.'''
    context=json.loads(input_context([],[],task))
    context['data']=data
    if feedback:
        context['review']=feedback
    prompt=json.dumps(context,ensure_ascii=False)
    contract=for_turn(prompt)
    report=dict(model=MODEL,purpose=name,prompt=context,instructions=contract,
                instructionsSha256=hashlib.sha256(contract.encode()).hexdigest(),commands=[])
    if name=='handoff':
        # Images are bound after inference; no target image bytes go to the model.
        report['figureImages']={item['key']:base64.b64encode((ROOT/item['path']).read_bytes()).decode('ascii')
                                for item in data['examples']}
    started=time.perf_counter()
    raw=[]
    try:
        with deadline(150):
            stream=stream_http('direct',prompt,lambda u:report.update(usage=u),model=MODEL,instructions_override=contract)
            def chunks():
                for delta in stream:
                    raw.append(delta)
                    yield delta
            try:
                measure(chunks(),report,vector_data=data)
            finally:
                stream.close()
        if len(report['commands'])!=1 or report['commands'][0].get('kind')!='vector':
            raise ValueError('Expected one data-bound vector template.')
    except Exception as exc:
        report.update(error=str(exc),rawOutput=''.join(raw))
    report['elapsedMs']=round(1000*(time.perf_counter()-started))
    file.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    if len(report['commands'])!=1 or report['commands'][0].get('kind')!='vector':
        raise RuntimeError(report.get('error','Expected one report panel.'))
    # A complete panel may arrive before a failed stream tail. Preserve the evidence.
    try:
        export(report,file.with_suffix('.png'))
    except Exception as exc:
        report['exportError']=str(exc)
        file.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        raise
    if report.get('error'):
        raise RuntimeError(report['error'])
    print(file.name,report['elapsedMs'],flush=True)

def data_for(name):
    rows=records()
    if name=='atlas':
        return next(data for data,_ in atlas_pages(rows) if data['group']=='runs')
    if name=='history':
        paired=[]
        for topic,arm in [('cdf','native'),('svd','discovery')]:
            for group in ('runs','repeats'):
                for cond in ('baseline',arm):
                    r=next(r for r in rows if (r['topic'],r['model'],r['group'],r['arm'])==(topic,'luna',group,cond))
                    paired.append({k:r[k] for k in ('topic','group','arm','first','status')})
        arms=[]
        for arm in ['baseline','library','witness','compact']:
            group=[r for r in rows if r['group']=='runs' and r['model']=='luna' and r['arm']==arm
                   and r['topic'] in ('cdf','svd','kd-tree','pipeline')]
            if len(group)!=4:
                raise ValueError('Missing one of the four matched historical cells.')
            arms.append(dict(arm=arm,n=len(group),clean=sum(r['status']=='complete' for r in group),
                             scores=[sum(r['scores'][j] for r in group) for j in range(3)]))
        return dict(paired=paired,arms=arms)
    if name=='handoff':
        from PIL import Image
        bank={r['id'] for r in json.loads((ENG/'prompts.json').read_text())}
        def arm_summary(batch,arm):
            selected=[r for r in rows if (r['group'],r['arm'])==(batch,arm)]
            return dict(attempts=len(selected),images=sum(bool(r['image']) for r in selected),
                        strict=sum(r['status']=='complete' and r['scores'][:2]==[2,2] and r['scores'][2]>=1
                                   for r in selected),
                        firstSeconds=round(median(r['first'] for r in selected if r['first'] is not None),2))
        paired=[dict(phase=phase,full=arm_summary(control,'current'),compact=arm_summary(payload,'payload'))
                for phase,control,payload in [('Development','selection','payload'),
                                              ('First transfer','confirmation','confirmation')]]
        examples=[]
        for key,batch in [('Original','payload'),('Close-ups','window-replay')]:
            path=ENG/batch/'sampling-jitter--luna--payload.png'
            with Image.open(path) as im:
                examples.append(dict(key=key,path=str(path.relative_to(ROOT)),width=im.width,height=im.height,
                                     sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return dict(bankSize=len(bank),bankTopicsTested=len({r['topic'] for r in rows if r['topic'] in bank
                    and r['group'] not in ('earlier trials','offline replays')}),paired=paired,
                    postfixCompact=arm_summary('postfix','payload'),postfixFull=arm_summary('postfix','current'),
                    bufferBefore=arm_summary('snapshot-check','payload'),bufferAfter=arm_summary('value-check','payload'),
                    bufferFinding='Faster value labels exposed a future buffer too early. Fixed on offline replay; automatic lifetime selection is unverified.',
                    examples=examples,technicalGrade='Both earned full fidelity, evidence and legibility on the same grading scale.',
                    nextEngineering='Test object creation and removal on fresh problems.',
                    nextIfAccepted='Use the accepted level as a reference when grading new subjects.',
                    nextIfRejected='Revise how the picture explains the mechanism before scaling up.',
                    priorStop='The previous batch ended and broad routing missed its promotion target. No reader decision was pending then.')
    if name=='latency':
        pairs=[]
        for r in rows:
            if r['group']!='payload':
                continue
            pair=dict(topic=r['topic'])
            for group,arm in [('selection','current'),('payload','payload')]:
                ref=next(x for x in rows if (x['group'],x['arm'],x['topic'])==(group,arm,r['topic']))
                d=json.loads((ROOT/ref['path']).read_text())
                first_text=d['firstTextMs']
                ready=d['firstRenderedPanelMs']
                draw_ms=d['panels'][0]['renderMs']
                pair[arm]=dict(firstTextMs=first_text,remainingCommandMs=round(ready-first_text-draw_ms,2),
                               localRenderMs=draw_ms,firstPanelMs=ready,status=ref['status'])
            pairs.append(pair)
        return dict(pairs=pairs,clock='Intervals begin at server request. Times in milliseconds.')
    if name=='selection':
        groups=[]
        for phase,batch,arm,label in [
                ('Development','selection','current','Full catalog'),
                ('Development','selection','shortlist','Shortlist'),
                ('Development','payload','payload','Data payload'),
                ('Transfer','confirmation','current','Full catalog'),
                ('Transfer','confirmation','payload','Data payload')]:
            subset=[r for r in rows if r['group']==batch and r['arm']==arm]
            if len(subset)!=(4 if phase=='Development' else 2) or any(not r['scores'] for r in subset):
                raise ValueError('Wait for all scored trials in '+batch)
            times=[r['first'] for r in subset if r['first'] is not None]
            cells=[dict(topic=r['topic'],seconds=r['first'],outcome=r['status'],
                        passed=r['status']=='complete' and r['scores'][:2]==[2,2] and r['scores'][2]>=1) for r in subset]
            groups.append(dict(phase=phase,arm=label,attempts=len(cells),panels=len(times),
                               medianSeconds=median(times) if times else None,passes=sum(c['passed'] for c in cells),cells=cells))
        replay=[r for r in rows if '/round2-replays/' in r['path']]
        return dict(groups=groups,strict='Complete stream, full fidelity and evidence, legibility at least 1/2',
                    transferGate='Both new payload trials must pass and median first panel must beat the full catalog.',
                    offlineRecovery=dict(attempts=len(replay),rendered=sum(bool(r['image']) for r in replay),
                                         passed=sum(r['scores'][:2]==[2,2] and r['scores'][2]>=1 for r in replay)))
    topics={r['id']:r for r in json.loads((ENG/'prompts.json').read_text())}
    pairs=[]
    for topic in sorted({r['topic'] for r in rows if r['group']=='round2'}):
        pair=dict(topic=topic,split=topics[topic]['split'])
        for arm in ('native','fieldguide'):
            r=next(r for r in rows if (r['group'],r['topic'],r['arm'])==('round2',topic,arm))
            if r['scores'] is None:
                raise ValueError('Finish independent scoring before asking Sol to report.')
            pair[arm]={k:r[k] for k in ('first','end','scores','status')}
            f,e,l=r['scores']
            pair[arm]['pass']=r['status']=='complete' and (f,e)==(2,2) and l>=1
        pairs.append(pair)
    return dict(pairs=pairs)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name',choices=REQUESTS)
    parser.add_argument('--attempt',type=int,default=1)
    parser.add_argument('--feedback',default='')
    args=parser.parse_args()
    draw(args.name,data_for(args.name),args.attempt,args.feedback)
