"""Run one fixed reference task. Example assets are disjoint from all evaluation topics."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from evaluation.data_reporting import cases as reporting_cases, drawer_context, load_case
from export_trial import export
from harness import for_turn, input_context, revision
from providers import DEFAULT_MODEL, stream_http
from trial import measure

ROOT = Path(__file__).resolve().parent
TOPICS = ('octrees', 'binary-search', 'four-card-code', 'four-card-parity')
STYLE = ROOT / 'evaluation/style-sweep.png'


def passage(topic):
    folder = ROOT / 'examples' / topic
    if topic == 'octrees':
        return json.loads((folder / 'luna-refinement-trial.json').read_text())['passage']
    return (folder / 'prompt.md').read_text().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('topic', nargs='?', choices=TOPICS)
    source.add_argument('--draft', type=Path, help='New text prompt for developing a reference figure.')
    source.add_argument('--data-case', choices=reporting_cases(), help='Run a pinned data-reporting prompt.')
    parser.add_argument('--model', default=DEFAULT_MODEL, help='Defaults to Sol 6.2.')
    parser.add_argument('--style', action='store_true')
    parser.add_argument('--revise', type=Path, help='Previous trial report to revise after human review.')
    parser.add_argument('--visual-review',action='store_true',help='Inspect the PNG from the previous trial during this revision.')
    parser.add_argument('--fields', nargs='+', help='Lock all other fields of a single-panel draft during review.')
    parser.add_argument('--feedback', help='Review notes for this revision only.')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.visual_review and (not args.revise or args.style or args.fields):
        parser.error('Use --visual-review with a previous text trial and feedback.')
    if args.fields and (not args.revise or args.style):
        parser.error('Scoped edits require a text-only revision.')
    if bool(args.revise) != bool(args.feedback):
        parser.error('Use --revise and --feedback together.')
    if args.style and not args.topic:
        parser.error("Image trials use the registered test topics to keep style material separate.")
    topic = args.topic or args.data_case or args.draft.stem
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / (topic + '-' + args.model + ('-style' if args.style else '-text'))
    dataset = None
    if args.data_case:
        case, dataset, digest = load_case(topic)
        prompt = case['prompt']
    else:
        prompt = passage(topic) if args.topic else args.draft.read_text().strip()
    image = STYLE.read_bytes() if args.style else None
    report = dict(topic=topic, model=args.model, revision=revision(), passage=prompt,
                  styleSha256=hashlib.sha256(image).hexdigest() if image else None, commands=[])
    context = input_context([], [], prompt)
    if dataset is not None:
        context = drawer_context(case, dataset, [], [], prompt)
        report.update(datasetSha256=digest, inputBytes=len(context.encode()))
    if args.revise:
        previous = json.loads(args.revise.read_text())
        if previous['passage'] != prompt or previous.get('styleSha256') != report['styleSha256']:
            parser.error('Revision requires a matching passage and style condition.')
        if previous.get('datasetSha256') != report.get('datasetSha256'):
            parser.error('Revision requires the same benchmark data snapshot.')
        data = json.loads(context)
        data.update(previousDrawing=previous.get('rawOutput') or previous['commands'], review=args.feedback,
                    instruction="Return the complete revised drawing.")
        context=json.dumps(data,ensure_ascii=False)
        report.update(review=args.feedback, previousRevision=previous['revision'],
                      previousModel=previous['model'])
    contract = for_turn(context)
    report.update(contractSha256=hashlib.sha256(contract.encode()).hexdigest(),
                  reasoningEffort=os.getenv('AUTOFIG_RESPONSES_EFFORT','low') if args.model=='gpt-6-luna' else 'default')
    if dataset is not None:
        report['instructions'] = contract
    preview=args.revise.with_suffix('.png').read_bytes() if args.visual_review else None
    if preview:report['previewSha256']=hashlib.sha256(preview).hexdigest()
    raw = []
    try:
        if args.fields:
            from review_edit import edit
            edit(previous,args.fields,args.feedback,report)
        else:
            limits = {'time_limit': 180} if dataset is not None else {}
            chunks = stream_http('direct', context, lambda usage: report.update(usage=usage),
                                 model=args.model, example_png=image, preview_png=preview,
                                 instructions_override=contract, **limits)
            def capture():
                for delta in chunks:
                    raw.append(delta)
                    yield delta
            try:
                measure(capture(), report, dataset=dataset)
            except (ValueError, KeyError, TypeError, IndexError):
                # Keep already-requested commands available for offline renderer repairs.
                for delta in chunks:
                    raw.append(delta)
                raise
            finally:
                chunks.close()
    except Exception as error:
        report['error'] = str(error)
    if dataset is not None or 'error' in report:
        report['rawOutput'] = ''.join(raw)
    png=stem.parent / (stem.name+'.png')
    if 'error' not in report:
        try:
            export(report,png)
        except Exception as error:
            report['exportError']=str(error)
    (stem.parent / (stem.name+'.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    failure=report.get('error') or report.get('exportError')
    if failure:
        png.unlink(missing_ok=True)
        raise SystemExit(failure)
    print(stem.name, report.get('firstRenderedPanelMs'), report.get('totalMs'), flush=True)


if __name__ == '__main__':
    main()
