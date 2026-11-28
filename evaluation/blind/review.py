"""Read one PNG in a fresh model request; calibration metadata stays local."""
import argparse
import hashlib
import io
import json
import os
import random
import sys
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from providers import stream_http

MODELS = {'luna': 'gpt-6-luna', 'terra': 'gpt-6.1-terra', 'sol': 'gpt-6.2-sol'}
DIMENSIONS = ('orientation', 'mechanism', 'evidence', 'legibility')
QUESTION = 'Read this figure and return your independent review.'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pixels_only(data):
    with Image.open(io.BytesIO(data)) as original:
        image = original.convert('RGBA')
        image.info.clear()
        buf = io.BytesIO()
        image.save(buf, format='PNG')
        return buf.getvalue()


def validate(raw):
    text = raw.strip()
    if text.startswith('```json\n') and text.endswith('```'):
        text = text[8:-3]
    result = json.loads(text)
    for key in ('likelyPrompt', 'mechanism', 'visibleTrace', 'ambiguity'):
        if not isinstance(result.get(key), str) or not result[key].strip():
            raise ValueError('Missing review field ' + key)
    if set(result['ratings']) != set(DIMENSIONS):
        raise ValueError('Expected all four rubric dimensions')
    for rating in result['ratings'].values():
        score = rating['score']
        if type(score) is not int or not 0 <= score <= 3 or not isinstance(rating['reason'], str) or not rating['reason'].strip():
            raise ValueError('Invalid rubric score or reason')
    return result


def run(path, model, output, rubric, expected_hash=None):
    data = path.read_bytes()
    if expected_hash and digest(data) != expected_hash:
        raise ValueError('Image differs from the frozen specimen: ' + str(path))
    image = pixels_only(data)
    record = dict(model=MODELS[model], imageSha256=digest(data), sentPngSha256=digest(image),
                  rubricSha256=digest(rubric.encode()), question=QUESTION, status='running')
    output.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the attempt before billing so interrupted runs remain visible.
    with output.open('x') as f:
        json.dump(record, f)
    started = time.monotonic()
    chunks = []
    try:
        for delta in stream_http('direct', QUESTION, lambda usage: record.update(usage=usage),
                                 model=MODELS[model], preview_png=image,
                                 instructions_override=rubric, output_limit=2400):
            chunks.append(delta)
        record['review'] = validate(''.join(chunks))
        record['status'] = 'complete'
    except Exception as exc:
        record.update(status='failed', error=str(exc))
    finally:
        record.update(elapsedMs=round(1000 * (time.monotonic() - started)), raw=''.join(chunks))
        temp = output.with_suffix('.tmp')
        temp.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
        os.replace(temp, output)
    print(output.name, record['status'], record.get('error',''), flush=True)
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', choices=MODELS)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--calibration', action='store_true')
    source.add_argument('--history', action='store_true', help='Review the four additional historical revision pairs')
    source.add_argument('--image', type=Path)
    parser.add_argument('--out', type=Path, help='New result JSON for a single PNG')
    args = parser.parse_args()
    rubric = (HERE/'rubric.txt').read_text()
    if args.image:
        if not args.out:
            parser.error('--image requires --out')
        sys.exit(0 if run(args.image,args.model,args.out,rubric)['status']=='complete' else 1)
    config_path = ROOT/'evaluation/human/comparison.json' if args.history else HERE/'calibration.json'
    config = json.loads(config_path.read_text())
    if digest(rubric.encode()) != config['rubricSha256']:
        parser.error('The historical calibration requires its frozen rubric.')
    cases = list(config['figures'])
    random.Random(4901).shuffle(cases)
    for case in cases:
        folder = HERE/('historical-runs' if args.history else 'runs')
        out = folder/f"{case['id']}--{args.model}.json"
        if out.exists():
            continue
        record = run(ROOT/case['path'], args.model, out, rubric, case['sha256'])
        if 'allowance' in record.get('error','').lower() or not record.get('raw') and record['status']=='failed':
            sys.exit(1)
