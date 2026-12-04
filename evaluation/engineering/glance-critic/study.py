"""Run the glance reviewer on the figures the reader scored, and compare it with the reader.

study.py run VERSION dev|held      ask the reviewer, with instructions/VERSION.txt; replies go to responses/VERSION-SPLIT/
study.py score VERSION dev|held    compare the saved replies with the reader's scores and with the two baselines
study.py seal VERSION STUDY        before the reader looks: save the reviewer's reply for each figure in STUDY's glance deck, in STUDY/critic/
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
BANK = ROOT / 'evaluation/engineering/library-ablation'


def held_out(topic):
    return int(hashlib.sha256(('autofig-glance-critic-v1/' + topic).encode()).hexdigest(), 16) % 2 == 1


def figures_scored():
    """Each figure the reader scored: the last score for the run, the note, and the exact PNG."""
    rows = []
    for file in sorted(BANK.glob('*/glances.jsonl')):
        last = {}
        for line in file.read_text().splitlines():
            if line.strip():
                row = json.loads(line)
                last[row['run']] = row
        for run, row in sorted(last.items()):
            topic = run.split('--')[0]
            rows.append(dict(id=file.parent.name + '--' + run, study=file.parent.name, run=run, topic=topic, held=held_out(topic),
                             score=row['score'], note=(row.get('note') or '').strip(), png=file.parent / 'figures' / (run + '.png')))
    return rows


def split(name):
    return [r for r in figures_scored() if r['held'] == (name == 'held')]


def run(version, name):
    import glance_review
    instructions = (HERE / 'instructions' / (version + '.txt')).read_text()
    out = HERE / 'responses' / f'{version}-{name}'
    out.mkdir(parents=True, exist_ok=True)

    def one(row):
        path = out / (row['id'] + '.json')
        if path.exists() and json.loads(path.read_text()).get('result'):
            return
        record = dict(figure=row['id'], png=str(row['png'].relative_to(ROOT)), pngSha256=hashlib.sha256(row['png'].read_bytes()).hexdigest())
        try:
            record['result'] = glance_review.review(row['png'].read_bytes(), record, instructions)
        except Exception as error:   # A failed call is an observation too.
            record['error'] = f'{type(error).__name__}: {error}'[:500]
        path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')
        print(row['id'], record.get('result', {}).get('score'), record.get('error', ''), flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, split(name)))


def seal(version, name):
    """The reviewer's prediction for each figure the reader is about to score. Saved with the picture's hash and the time."""
    from datetime import datetime, timezone
    import glance_review
    import library_ablation
    instructions = (HERE / 'instructions' / (version + '.txt')).read_text()
    out = BANK / name / 'critic'
    out.mkdir(exist_ok=True)
    if library_ablation.glances(name):
        raise SystemExit('The reader has scored figures of this study. A prediction made now is not sealed.')
    for stem in library_ablation.glance_deck(name)['runs']:
        path, png = out / (stem + '.json'), BANK / name / 'figures' / (stem + '.png')
        if path.exists() and json.loads(path.read_text()).get('result'):
            continue
        record = dict(figure=stem, instruction=version, pngSha256=hashlib.sha256(png.read_bytes()).hexdigest(), sealed=datetime.now(timezone.utc).isoformat())
        try:
            record['result'] = glance_review.review(png.read_bytes(), record, instructions)
        except Exception as error:
            record['error'] = f'{type(error).__name__}: {error}'[:500]
        path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')
        print(stem, record.get('result', {}).get('score'), record.get('error', ''), flush=True)


def words(row):
    import figures
    record = json.loads((BANK / row['study'] / 'runs' / (row['run'] + '.json')).read_text())
    panel = next(c for c in record['commands'] if c.get('op') == 'panel')
    svg = figures.render(panel)
    return sum(len(t.split()) for t in re.findall(r'<text[^>]*>([^<]+)</text>', svg)) + len(panel.get('headline', '').split())


def flagged(row):
    marks = BANK / row['study'] / 'figures' / (row['run'] + '.marks.json')
    return bool(json.loads(marks.read_text())['defects']) if marks.exists() else None


def rank(values):
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks, i = [0.0] * len(values), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in order[i:j + 1]:
            ranks[k] = (i + j) / 2
        i = j + 1
    return ranks


def spearman(a, b):
    ra, rb = rank(a), rank(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    top = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    low = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** .5
    return round(top / low, 2) if low else None


def table(rows, call):
    """Sensitivity, specificity and their mean for CALL(row) -> True when the figure is called 'below 5'."""
    low, top = [r for r in rows if r['score'] < 5], [r for r in rows if r['score'] == 5]
    hit, clear = sum(bool(call(r)) for r in low), sum(not call(r) for r in top)
    return dict(sensitivity=f'{hit} of {len(low)}', specificity=f'{clear} of {len(top)}',
                balanced=round((hit / len(low) + clear / len(top)) / 2, 2) if low and top else None)


def score(version, name):
    rows, out = split(name), HERE / 'responses' / f'{version}-{name}'
    for row in rows:
        path = out / (row['id'] + '.json')
        saved = json.loads(path.read_text()) if path.exists() else {}
        row['critic'] = (saved.get('result') or {}).get('score')
        row['causes'] = (saved.get('result') or {}).get('causes', [])
        row['words'], row['flagged'] = words(row), flagged(row)
    answered = [r for r in rows if r['critic']]
    limit = word_limit()
    told = dict(version=version, split=name, figures=len(rows), noReply=[r['id'] for r in rows if not r['critic']],
                critic=table(answered, lambda r: r['critic'] < 5), flags=table(rows, lambda r: r['flagged']),
                words=dict(table(rows, lambda r: r['words'] > limit), limit=limit),
                spearman=spearman([r['critic'] for r in answered], [r['score'] for r in answered]),
                byReaderScore={s: sorted(r['critic'] for r in answered if r['score'] == s) for s in (1, 2, 3, 4, 5)})
    (HERE / f'result-{version}-{name}.json').write_text(json.dumps(dict(told, figures_=[
        dict(id=r['id'], reader=r['score'], note=r['note'], critic=r['critic'], causes=r['causes'], words=r['words'], flagged=r['flagged']) for r in rows]),
        ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(told, indent=1))
    return rows


def word_limit():
    """The word count that best splits the development figures. Set on development only."""
    rows = split('dev')
    for row in rows:
        row['words'] = words(row)
    best = max(sorted({r['words'] for r in rows}), key=lambda n: table(rows, lambda r: r['words'] > n)['balanced'])
    return best


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'seal':
        seal(sys.argv[2], sys.argv[3])
    elif len(sys.argv) != 4 or sys.argv[1] not in ('run', 'score') or sys.argv[3] not in ('dev', 'held'):
        sys.exit(__doc__)
    else:
        (run if sys.argv[1] == 'run' else score)(sys.argv[2], sys.argv[3])
