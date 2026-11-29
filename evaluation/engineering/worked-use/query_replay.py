"""Add a mechanically checked occupancy query to the saved construction."""
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from export_trial import export
from review_studio import create, database, pin_objective, revision


def main():
    source = HERE / 'minkowski--luna--baseline.json'
    original = json.loads(source.read_bytes())
    plate, = original['commands']
    assert 'cy=315, r=112, x1=260, x2=740' in plate['program']
    old = 'x:cx+r+16,y:cy+34'
    assert plate['program'].count(old) == 1
    plate = dict(plate, program=plate['program'].replace(old, 'x:cx+r-38,y:cy+36'))
    radius, length = 112, 480
    queries = [dict(name=name, along=along, distance=radius*radii, radii=radii)
               for name, along, radii in [('P', 141, .7), ('Q', 340, 1.3)]]
    assert all(0 < q['along'] < length for q in queries)
    assert [q['distance'] <= radius for q in queries] == [True, False]
    inline = dict(id='use-the-sweep', op='panel', kind='vector', height=350,
                  title='Will the Moving Disk Touch the Obstacle?',
                  program=(HERE/'sweep-query.js').read_text(), data=dict(radius=radius, length=length, queries=queries))
    p = HERE/'minkowski--local--clearance-example.json'
    record = dict(mode='offline', sourceBatch=HERE.name, source=source.name,
                  condition='addition of a checked application', commands=[plate, inline],
                  originalQuestion=original['prompt'], layout={})
    begin=time.monotonic()
    export(record, p.with_suffix('.png'), layout=record['layout'])
    record['elapsedMs']=round((time.monotonic()-begin)*1000)
    assert not any(a['clipped'] or a['overlapCount'] for a in record['layout']['panels'])
    png = p.with_suffix('.png').read_bytes()
    parent = HERE/'minkowski--local--construction.json'
    construction = dict(mode='offline', sourceBatch=HERE.name, source=source.name,
                        condition='move the construction label away from the contour', commands=[plate], layout={})
    export(construction, parent.with_suffix('.png'), layout=construction['layout'])
    assert not any(a['clipped'] or a['overlapCount'] for a in construction['layout']['panels'])
    parent_png = parent.with_suffix('.png').read_bytes()
    construction['imageSha256'] = hashlib.sha256(parent_png).hexdigest()
    parent.write_text(json.dumps(construction,indent=2,ensure_ascii=False)+'\n')
    parent_sha = hashlib.sha256(parent_png).hexdigest()
    child_sha = hashlib.sha256(png).hexdigest()
    room = 'worked-use-minkowski-'+parent_sha[:10]
    ident = 'clearance-'+child_sha[:10]
    record.update(room=room, revision=ident, parentSha256=parent_sha, imageSha256=child_sha)
    p.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
    with database() as db:
        create(db,room,'A Segment Swept by a Disk',original['prompt'],'Luna construction with local label spacing',[plate],parent_png)
        pin_objective(db,room,original['prompt'])
        revision(db,room,ident,'initial','Append one use of the same capsule: tell whether the disk will touch either marked point.',
                 'Local clearance example',[plate,inline],png)
    print(room,ident)


if __name__ == '__main__':
    main()
