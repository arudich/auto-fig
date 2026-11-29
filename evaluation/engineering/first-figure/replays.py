"""Exercise fail-fast boundaries and missing primitive support from exact saved output."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT))

from app import events
from export_trial import export
from trial import measure


def save(path, record):
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')


def stop_replay(topic):
    source = HERE.parent/'model-transfer'/f'{topic}--luna--current.json'
    raw = json.loads(source.read_bytes())['rawOutput']
    split = 0
    decoder = json.JSONDecoder()
    while split < len(raw):
        nonspace = len(raw[split:]) - len(raw[split:].lstrip())
        split += nonspace
        if raw[split:split+1] != '{':
            break
        _, split = decoder.raw_decode(raw, split)
    assert split and split < len(raw)

    def stream():
        yield raw[:split]
        yield raw[split]
        raise AssertionError('The parser read beyond the impossible command boundary.')

    record = dict(id=topic,mode='offline',sourceBatch=source.parent.name,source=source.name,
                  replayAuthor='local',replayLabel='Fail-Fast Boundary',sourceOffset=split,commands=[])
    try:
        measure(stream(),record)
    except Exception as exc:
        record['error'] = str(exc)
    record['passed'] = (record.get('error') == 'Unexpected text after a drawing command.'
                        and any(p['op']=='panel' for p in record['commands']))
    save(HERE/f'{topic}--local--boundary.json',record)
    return record['passed']


def render_replay(batch, filename):
    source = HERE.parent/batch/filename
    saved = json.loads(source.read_bytes())
    record = dict(id=saved['id'],mode='offline',sourceBatch=source.parent.name,source=source.name,
                  replayAuthor='local',replayLabel='Rectangle Helper',commands=[],layout={})
    output = HERE/f"{saved['id']}--local--rectangle.json"
    try:
        measure([saved['rawOutput']],record)
        export(record,output.with_suffix('.png'),layout=record['layout'])
        record['imageSha256'] = sha256(output.with_suffix('.png').read_bytes()).hexdigest()
    except Exception as exc:
        record['error'] = str(exc)
    save(output,record)
    return 'imageSha256' in record


if __name__ == '__main__':
    names = ('cfl','clt','jacobian','mpc','pareto','pca','poisson-surface','rank-one')
    boundary = {topic:stop_replay(topic) for topic in names}
    restored = {file.split('--')[0]:render_replay(folder,file) for folder,file in (
        ('model-transfer','cluster-membership--luna--current.json'),
        ('first-figure','cfl--luna--single-plate.json'))}
    print('Early exits',boundary,'New local renders',restored)
