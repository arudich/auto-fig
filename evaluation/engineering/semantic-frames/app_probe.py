"""Verify one compact draw and one compact patch through the live local app."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter
from urllib.request import Request, urlopen

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from export_trial import export


PROMPT=('Draw two transfer curves over inputs 0 to 1. Label the blue curve Linear with y=x and the '
        'orange curve Quadratic with y=x^2. At the shared input x=0.8 show the measured output beside '
        'each curve. Keep a common scale, use named functions and computed value labels. '
        'Use data-first frames.')
EDIT=('Replace the quadratic response with y=x^4 and rename it Quartic. Show the new output at the '
      'same input x=0.8. Keep every other plotted quantity, layout choice and color.')


def turn(ident,text,scene):
    target=HERE/'app-probe'
    target.mkdir(exist_ok=True)
    path=target/f'{ident}--sol--app.json'
    body=dict(provider='direct',model='gpt-6.2-sol',session='data-first-app-probe',
              text=text,recent=[PROMPT] if scene else [],scene=scene,capture=True)
    if scene:
        body['originalObjective']=PROMPT
    report=dict(id=ident,model=body['model'],condition='app',prompt=text,commands=[],panels=[],bankStage='development')
    with path.open('x') as output:
        json.dump(dict(report,status='running'),output)
    start=perf_counter()
    elapsed=lambda: round(1000*(perf_counter()-start))
    try:
        origin='http://127.0.0.1:8767'
        request=Request(origin+'/api/turn',data=json.dumps(body).encode(),
                        headers={'Content-Type':'application/json','Origin':origin})
        with urlopen(request,timeout=95) as reply:
            for line in reply:
                event=json.loads(line)
                if event['type']=='context':
                    report.update(instructions=event['instructions'],context=json.loads(event['prompt']))
                if event['type']=='modelText':
                    report['firstTextMs']=elapsed()
                if event['type']=='command':
                    report['commands'].append(event['command'])
                    if 'svg' in event:
                        report.setdefault('firstRenderedPanelMs',elapsed())
                        report['panels'].append(dict(id=event['command']['id'],kind=event['command']['kind'],
                                                     renderMs=event['renderMs']))
                if event['type']=='record':
                    report.update(rawOutput=event['output'],usage=event['usage'])
                if event['type']=='done':
                    report['totalMs']=elapsed()
                if event['type']=='error':
                    report['error']=event['message']
        if 'totalMs' not in report or not report['panels']:
            report.setdefault('error','The local app did not finish a rendered command.')
    except (OSError,ValueError) as exc:
        report['error']=str(exc)
    report.update(status='failed' if 'error' in report else 'complete',elapsedMs=elapsed())
    if report['panels']:
        try:
            export(report,path.with_suffix('.png'),layout=report.setdefault('layout',{}))
        except (OSError,ValueError) as exc:
            report['exportError']=str(exc)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(path)
    print(ident,report['status'],report.get('firstRenderedPanelMs'),report.get('error',''),flush=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume',type=Path,help='Use an exact renderer replay of the saved initial response.')
    args=parser.parse_args()
    example=json.loads(args.resume.read_bytes()) if args.resume else turn('transfer-curve-before',PROMPT,[])
    if example['status']=='complete':
        turn('transfer-curve-edit',EDIT,example['commands'])
