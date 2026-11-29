"""Verify the rendering fix on untouched JavaScript from two Sol drawings."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from export_trial import export
from figures import render
from trial import measure


def replay(topic, substrings, folder=HERE):
    source = folder/f'{topic}--sol--current.json'
    saved = json.loads(source.read_bytes())
    record = dict(id=topic, mode='offline', source=source.name, sourceBatch=folder.name,
                  replayAuthor='local', replayLabel='TeX Escape Repair', commands=saved['commands'],
                  layout={}, recoveredCommands=[])
    output = folder / f'{topic}--local--math.json'
    try:
        if not record['commands']:
            measure([saved['rawOutput']], record)
        for panel in record['commands']:
            if panel['op'] == 'panel':
                root = ElementTree.fromstring(render(panel))
                record['recoveredCommands'].extend(n.get('aria-label') for n in root.iter()
                                                   if n.get('aria-label'))
        for text in substrings:
            assert any(text in label for label in record['recoveredCommands']), text
        export(record, output.with_suffix('.png'), layout=record['layout'])
        record['imageSha256'] = sha256(output.with_suffix('.png').read_bytes()).hexdigest()
    except Exception as exc:
        record['error'] = str(exc) or type(exc).__name__
        raise
    finally:
        output.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    replay('jacobian', [r'\leq', r'\quad'])
    replay('buckling', [r'\mathrm{cr}', r'\pi', r'\sqrt{I/A}'])
    replay('green-theorem', [r'\mathbf{F}'], HERE.parent/'sol-validation')
