"""Replay the exact data-only response after adding header wrapping."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from export_trial import export
from trial import measure


def main():
    source = HERE / 'cache-stride--luna--data.json'
    saved = json.loads(source.read_bytes())
    payload = json.loads(saved['rawOutput'])
    addresses = [int(row[1][1], 16) for row in payload['rows'][1:]]
    line = {}
    for index, address in enumerate(addresses, 1):
        tag, slot = divmod(address, 4)
        assert slot == 0 and line.get(slot) != tag
        assert payload['rows'][index][1][2:5] == [str(slot), str(tag), 'No']
        line[slot] = tag
    assert len(addresses) == 8 and len(line) == 1
    record = dict(mode='offline', sourceBatch=HERE.name, source=source.name,
                  replayAuthor='local', replayLabel='Same Data With Wrapped Headers',
                  commands=[], layout={})
    output = HERE / 'cache-stride--local--header-wrap.json'
    try:
        measure([saved['rawOutput']], record, payload_kind='state-rows')
        export(record, output.with_suffix('.png'), layout=record['layout'])
        record['imageSha256'] = hashlib.sha256(output.with_suffix('.png').read_bytes()).hexdigest()
    except Exception as exc:
        record['error'] = str(exc)
        raise
    finally:
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
