"""Run explicitly selected live benchmark cells with the connected subscription."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.learning.coverage import STAGES, assigned_stage
from export_trial import export
from harness import for_turn, input_context
from operation_guide import focused, payload_contract, shortlist
from providers import stream_http
from trial import measure

MODELS = {'luna':'gpt-6-luna', 'terra':'gpt-6.1-terra', 'sol':'gpt-6.2-sol'}
CONDITIONS = sorted(p.stem for p in (HERE/'contracts').glob('*.txt')) + ['current','shortlist','payload']


@contextmanager
def deadline(seconds):
    # Local benchmark CLI runs on macOS/Linux. The socket timeout alone permits
    # an indefinitely long stream when the provider keeps the connection alive.
    def expired(*_):
        raise TimeoutError(f'Inference exceeded {seconds} seconds.')
    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def run(row, model, condition, folder, timeout, contract_override=None, *, example_png=None,
        panel_kind=None, capture_first=False, renderer_digest=None):
    name = f"{row['id']}--{model}--{condition}"
    report_path = folder / (name+'.json')
    context = input_context([], [], row['prompt'])
    contract = contract_override or (for_turn(context) if condition in ('current','shortlist','payload')
                else (HERE/'contracts'/(condition+'.txt')).read_text())
    if condition=='shortlist':
        contract=focused(row['prompt']) or for_turn(context)
    kind=panel_kind
    if condition=='payload':
        contract=payload_contract(row['prompt']) or for_turn(context)
        names=shortlist(row['prompt'])
        kind=names[0] if names else None
    digest = hashlib.sha256(contract.encode()).hexdigest()
    if contract_override or condition in ('current','shortlist','payload'):
        contract_dir = folder/'contracts'
        contract_dir.mkdir(exist_ok=True)
        contract_path = contract_dir/(digest+'.txt')
        if not contract_path.exists():
            temporary_contract = contract_dir/f'{digest}-{os.getpid()}.tmp'
            temporary_contract.write_text(contract)
            temporary_contract.replace(contract_path)
    report = dict(id=row['id'],model=MODELS[model],condition=condition,commands=[],
                  prompt=row['prompt'],instructionsSha256=digest,
                  bankStage=assigned_stage(row),context=json.loads(context),timeoutSeconds=timeout,
                  reasoningEffort=os.getenv('AUTOFIG_RESPONSES_EFFORT','low') if model=='luna' else 'provider default')
    if kind:
        report['payloadKind']=kind
    if example_png is not None:
        report['styleSha256']=hashlib.sha256(example_png).hexdigest()
    if renderer_digest is not None:
        report['rendererSha256']=renderer_digest
    try:
        with report_path.open('x') as claim:
            json.dump(dict(report,status='running'),claim)
    except FileExistsError:
        print('Existing', name, flush=True)
        return
    started = time.perf_counter()
    raw = []
    try:
        with deadline(timeout):
            stream = stream_http('direct', context, lambda u: report.update(usage=u),
                                 model=MODELS[model], instructions_override=contract, example_png=example_png)
            def capture():
                for chunk in stream:
                    raw.append(chunk)
                    yield chunk
            received=capture()
            try:
                measure(received,report,payload_kind=kind)
            except (ValueError,RuntimeError):
                # Preserve the failing command and the usage of the same request.
                # The request deadline still bounds a provider that leaves the stream open.
                try:
                    for _ in received:
                        pass
                except Exception as tail_error:
                    report['streamError']=str(tail_error) or type(tail_error).__name__
                raise
            finally:
                stream.close()
    except (Exception, KeyboardInterrupt) as exc:
        report.update(error=str(exc) or type(exc).__name__,rawOutput=''.join(raw))
        if isinstance(exc,KeyboardInterrupt):
            report['status']='interrupted'
    report['rawOutput'] = ''.join(raw)
    report['status'] = report.get('status') or ('failed' if 'error' in report else 'complete')
    report['elapsedMs'] = round((time.perf_counter()-started)*1000)
    panels = [c for c in report['commands'] if c['op']=='panel']
    if panels:
        image_path = folder/(name+'.png')
        try:
            export(report, image_path, layout=report.setdefault('layout',{}))
        except Exception as exc:
            report['exportError']=str(exc)
        if capture_first:
            first = dict(id=panels[0]['id'], layout={})
            report['firstFigure'] = first
            try:
                if (image_path.is_file() and not report.get('exportError') and len(panels)==1
                        and all(c['op'] in ('panel','noop') for c in report['commands'])):
                    first_path = image_path
                    first['layout'] = report['layout']
                else:
                    first_path = folder/(name+'-first.png')
                    export(report, first_path, first=True, layout=first['layout'])
                first.update(path=first_path.name, sha256=hashlib.sha256(first_path.read_bytes()).hexdigest())
            except Exception as exc:
                first['error'] = str(exc)
    temporary = report_path.with_suffix('.tmp')
    temporary.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    temporary.replace(report_path)
    print(name, report.get('firstRenderedPanelMs'), report.get('totalMs'),
          report.get('error') or report.get('exportError') or 'ok', flush=True)
    if report.get('status')=='interrupted':
        raise SystemExit(130)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',choices=MODELS,default='sol',help='Defaults to Sol 6.2.')
    parser.add_argument('--condition',choices=CONDITIONS,required=True)
    parser.add_argument('ids',nargs='+')
    parser.add_argument('--split', choices=STAGES, help='Select the assigned evaluation stage. Defaults to development.')
    parser.add_argument('--include-holdout',action='store_true',help='Explicitly score reserved prompts.')
    parser.add_argument('--timeout',type=int,default=90,help='Inference deadline in seconds per request.')
    parser.add_argument('--prompts',type=Path,default=HERE/'prompts.json')
    parser.add_argument('--out',type=Path,default=HERE/'runs')
    args = parser.parse_args()
    if args.timeout<=0:
        parser.error('Choose a positive timeout.')
    rows = {r['id']:r for r in json.loads(args.prompts.read_text())}
    for key in args.ids:
        if key not in rows:
            parser.error('Unknown prompt ID: '+key)
        stage = assigned_stage(rows[key])
        if stage != (args.split or 'development') and not (not args.split and args.include_holdout and stage=='test'):
            parser.error(f'{key} belongs to {stage}. Select that stage explicitly.')
    args.out.mkdir(parents=True,exist_ok=True)
    for key in dict.fromkeys(args.ids):
        run(rows[key],args.model,args.condition,args.out,args.timeout)
