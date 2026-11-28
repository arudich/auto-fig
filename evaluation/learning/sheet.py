"""Translate one framed native drawing into the ordinary validated panel stream."""
import json


def commands(chunks):
    pending = ''
    lines = []
    complete = False
    size = 0
    for chunk in chunks:
        size += len(chunk)
        if size > 48000:
            raise ValueError('Sheet source exceeded the size limit.')
        pending += chunk
        while '\n' in pending:
            line, pending = pending.split('\n', 1)
            if complete:
                if line.strip():raise ValueError('Unexpected content after the sheet.')
            elif line.strip() == '```' and len(lines) >= 4:
                yield encode(lines)
                complete = True
            else:
                lines.append(line.rstrip('\r'))
    if complete:
        if pending.strip():raise ValueError('Unexpected content after the sheet.')
    elif pending.strip() == '```':
        yield encode(lines)
    else:
        raise ValueError('Missing closing sheet fence.')


def encode(lines):
    if len(lines)<4 or lines[2].strip() not in ('```js','```javascript','```'):
        raise ValueError('Expected a headline, height and fenced JavaScript.')
    headline=lines[0].strip()
    if not headline or len(headline)>120:raise ValueError('Invalid sheet headline.')
    height=int(lines[1].strip())
    if not 320<=height<=1400:raise ValueError('Invalid sheet height.')
    return json.dumps(dict(op='panel',id='main',kind='vector',headline=headline,title=headline,
                           height=height,program='\n'.join(lines[3:])))
