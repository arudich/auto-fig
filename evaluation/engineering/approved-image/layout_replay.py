"""Compare two readable layouts built from identical verified Bloom-filter data."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from export_trial import export
from review_studio import create, database, pin_objective, revision


SOURCE = 'bloom--luna--approved-image.json'
QUESTION = 'Insert two keys into a small Bloom filter. Show one absent key that passes the membership test anyway.'


def bloom_example():
    # Keep a single table of hash outputs for insertion and query.
    outputs = {'maple': [0, 5], 'cedar': [2, 7], 'birch': [0, 7]}
    inserted = ['maple', 'cedar']
    state = [-1] * 8
    states = []
    for owner, key in enumerate(inserted):
        for bit in outputs[key]:
            state[bit] = owner
        states.append(state.copy())
    query = 'birch'
    assert query not in inserted and [state[i] for i in outputs[query]] == [0, 1]
    return dict(width=len(state), states=states,
                inserts=[dict(key=k, bits=outputs[k]) for k in inserted],
                query=dict(key=query, bits=outputs[query]))


def draw_variant(name, history, model_title):
    panel = dict(op='panel', id='example', kind='vector', height=618, span='full',
                 title='Why Bloom Filters Can Match an Absent Key',
                 headline='Why Bloom Filters Can Match an Absent Key',
                 program=(HERE/'bloom-layout.js').read_text(),
                 data=dict(bloom_example(), history=history))
    output = HERE/f'bloom--local--{name}.json'
    record = dict(mode='offline', sourceBatch=HERE.name, source=SOURCE,
                  replayAuthor='local', replayLabel=model_title,
                  layout={}, commands=[panel], originalQuestion=QUESTION)
    export(record, output.with_suffix('.png'), layout=record['layout'])
    png = output.with_suffix('.png').read_bytes()
    assert not any(p['clipped'] or p['overlapCount'] for p in record['layout']['panels'])
    record['imageSha256'] = sha256(png).hexdigest()
    output.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
    return panel, output.with_suffix('.png'), png, record['imageSha256']


def main():
    picture = json.loads((HERE / SOURCE).read_bytes())
    assert picture['prompt'] == QUESTION
    a, path_a, png_a, sha_a = draw_variant('bit-sources', False, 'One Bit Array with Sources')
    b, path_b, png_b, sha_b = draw_variant('bit-history', True, 'The Bit Array After Each Insertion')
    room = 'image-reference-bloom-'+sha_a[:10]
    ident = 'bit-history-'+sha_b[:10]
    with database() as db:
        create(db, room, 'Bloom Filter False Positive', QUESTION, 'Local source view', [a], png_a)
        pin_objective(db, room, QUESTION)
        revision(db, room, ident, 'initial',
                 'Keep the exact bit positions and query. Show the bitmap before and after each insertion.',
                 'Local state history', [b], png_b)
    comparison = dict(room=room, revision=ident, question=QUESTION,
                      choices=[dict(key='One Bit Array with Sources', path=str(path_a.relative_to(ROOT)), sha256=sha_a),
                               dict(key='Bitmap After Each Insertion', path=str(path_b.relative_to(ROOT)), sha256=sha_b)])
    (HERE/'comparison.json').write_text(json.dumps(comparison,indent=2,ensure_ascii=False)+'\n')
    print(room, ident)


if __name__ == '__main__':
    main()
