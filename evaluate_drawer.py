"""Run one fixed reference task. Example assets are disjoint from all evaluation topics."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from export_trial import export
from harness import for_turn, input_context, revision
from providers import MODEL, stream_http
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
    source.add_argument('--draft', type=Path, help='New text prompt for developing a reference with either model.')
    parser.add_argument('--model', help='Defaults to Sol for new drafts and Luna for registered tasks.')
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
    if args.draft and args.style:
        parser.error("Image trials use the registered test topics to keep style material separate.")
    args.model = args.model or (MODEL if args.draft else 'gpt-6-luna')
    topic = args.topic or args.draft.stem
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / (topic + '-' + args.model + ('-style' if args.style else '-text'))
    prompt = passage(topic) if args.topic else args.draft.read_text().strip()
    image = STYLE.read_bytes() if args.style else None
    report = dict(topic=topic, model=args.model, revision=revision(), passage=prompt,
                  styleSha256=hashlib.sha256(image).hexdigest() if image else None, commands=[])
    context = input_context([], [], prompt)
    if args.revise:
        previous = json.loads(args.revise.read_text())
        if previous['passage'] != prompt or previous.get('styleSha256') != report['styleSha256']:
            parser.error('Revision requires a matching passage and style condition.')
        data = json.loads(context)
        data.update(previousDrawing=previous.get('rawOutput') or previous['commands'], review=args.feedback,
                    instruction="Return the complete revised drawing.")
        context=json.dumps(data,ensure_ascii=False)
        report.update(review=args.feedback, previousRevision=previous['revision'],
                      previousModel=previous['model'])
    report.update(contractSha256=hashlib.sha256(for_turn(context).encode()).hexdigest(),
                  reasoningEffort=os.getenv('AUTOFIG_RESPONSES_EFFORT','low') if args.model=='gpt-6-luna' else 'default')
    preview=args.revise.with_suffix('.png').read_bytes() if args.visual_review else None
    if preview:report['previewSha256']=hashlib.sha256(preview).hexdigest()
    raw = []
    try:
        if args.fields:
            from review_edit import edit
            edit(previous,args.fields,args.feedback,report)
        else:
            chunks = stream_http('direct', context, lambda usage: report.update(usage=usage),
                                 model=args.model, example_png=image, preview_png=preview)
            def capture():
                for delta in chunks:
                    raw.append(delta)
                    yield delta
            try:
                measure(capture(), report)
            except (ValueError, KeyError, TypeError, IndexError):
                # Keep already-requested commands available for offline renderer repairs.
                for delta in chunks:
                    raw.append(delta)
                raise
            finally:
                chunks.close()
    except Exception as error:
        report['error'] = str(error)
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
