"""Account for persisted live bank attempts without conflating exposure and success."""
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BANK = ROOT / 'evaluation/engineering/prompts.json'
STAGES = ('development', 'validation', 'test')


def read(path):
    return json.loads(path.read_bytes())


def manifest():
    split = read(HERE / 'splits.json')
    if hashlib.sha256(BANK.read_bytes()).hexdigest() != split['bankSha256']:
        raise ValueError('Bank changed. Version and reconcile its evaluation split before running it.')
    return split


def assigned_stage(row):
    """Reserve known IDs even when an experiment paraphrases them."""
    return manifest()['assignments'].get(row['id'], 'test' if row.get('split') == 'holdout' else 'development')


@lru_cache(maxsize=8192)
def metadata(path, mtime, size):
    # Cache tiny index entries, never image bytes or full model responses.
    obj = read(path)
    if (not isinstance(obj, dict) or not isinstance(obj.get('commands'), list)
            or not obj.get('model') or obj.get('mode') == 'offline' or obj.get('phase') == 'planning'):
        return None
    prompt = obj.get('prompt', obj.get('passage'))
    complete = (obj.get('totalMs') is not None and not obj.get('error') and not obj.get('exportError')
                and obj.get('status') not in ('running', 'failed', 'interrupted')
                and any(c.get('op') == 'panel' for c in obj['commands']))
    return obj.get('id'), prompt if isinstance(prompt, str) else None, complete


def coverage():
    bank = read(BANK)
    prompts = {row['prompt']: row['id'] for row in bank}
    split = manifest()
    assignments = split['assignments']
    exact, related, complete = defaultdict(list), defaultdict(list), defaultdict(list)
    unreadable = []
    for base in (ROOT / 'evaluation', ROOT / 'examples'):
        for path in base.rglob('*.json'):
            ref = str(path.relative_to(ROOT))
            try:
                stat = path.stat()
                entry = metadata(path, stat.st_mtime_ns, stat.st_size)
            except (FileNotFoundError, json.JSONDecodeError):
                unreadable.append(ref)
                continue
            if not entry:
                continue
            recorded_id, prompt, finished = entry
            ident = prompts.get(prompt)
            if ident:
                exact[ident].append(ref)
                if finished and path.with_suffix('.png').is_file():
                    complete[ident].append(ref)
            elif recorded_id in assignments:
                related[recorded_id].append(ref)
    rows = [dict(id=k, domain=row['domain'], style=row['style'], split=assignments[k],
                 challengeOnly=k in split['challengeOnly'], exact=sorted(exact[k]), completed=sorted(complete[k]), related=sorted(related[k]))
            for row in bank for k in [row['id']]]
    counts = {stage: sum(row['split'] == stage for row in rows) for stage in STAGES}
    return dict(total=len(rows), counts=counts, unreadable=unreadable, rows=rows,
                exactCovered=dict(Counter(r['split'] for r in rows if r['exact'])),
                completedCovered=dict(Counter(r['split'] for r in rows if r['completed'])))


if __name__ == '__main__':
    print(json.dumps(coverage(), indent=2))
