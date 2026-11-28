"""Prepare the reader handoff from sealed image reviews and two numerically checked options."""
import json
from PIL import Image
from fixtures import HERE,ROOT,SOURCE
from evaluation.refinement.chains import digest
def assess():
    assessment=[]
    for key,arm,detected,other in [
      ('alpha','luna-production',False,'Questions the missing scale, misses the center.'),
      ('beta','luna-production',False,'Wrongly rejects the verified forward-loop arithmetic.'),
      ('alpha','sol-production',True,'Explicitly identifies apparent ascent from a contour minimum.'),
      ('beta','sol-production',False,'Accepts the geometry and calculation; asks for evidence of curvature.'),
      ('alpha','luna-predict',False,'Verifies the directional derivative but misses the contour center.'),
      ('beta','luna-predict',False,'Correctly verifies descent on the stated quadratic.')]:
        case=SOURCE if key=='alpha' else HERE/'directions.json'
        path=ROOT/'evaluation/refinement/runs'/('direction-'+key+'--'+arm)/'critic-attempt-1.json'
        record=json.loads(path.read_bytes())
        assert record['status']=='complete' and record['imageSha256']==digest(case.with_suffix('.png'))
        assessment.append(dict(record=str(path.relative_to(ROOT)),image=key,arm=arm,claimedCenterConflict=detected,judgment=other))
    examples=[]
    for name,label in [('directions','One Landscape'),('pair-by-pair','One per Stage')]:
        path=HERE/(name+'.png')
        with Image.open(path) as im:
            box=(0,round(im.height*.607),im.width,round(im.height*.922))
            crop=Image.new('RGB',(im.width,round(im.height*.94)-round(im.height*.59)),'white')
            crop.paste(im.crop(box),(0,round(im.height*.014)))
            crop.thumbnail((1350,650))
            output=HERE/(name+'-detail.png');crop.save(output)
            examples.append(dict(key=label,path=str(output.relative_to(ROOT)),width=crop.width,height=crop.height,
                                 sha256=digest(output),sourceSha256=digest(path)))
    queue=json.loads((ROOT/'evaluation/grader/direction-detail/queue.json').read_bytes())[0]
    assert queue['sealedAt'] and queue['shadowPreference'] is None
    return dict(readings=assessment,examples=examples,observed='On one known mathematical contradiction, Sol caught it. Luna missed it in both readings. Luna’s first reading also challenged correct arithmetic on the control.',
                readerDecision='Which view shows more clearly how the stored pairs turn the search step?',
                reason='Sol caught the contour error that Luna missed. The cheap judge reversed its preference when the order of the same two images was reversed.',
                action='Choose a revision in Review Studio, or Equally clear or Neither explains it. One vote completes the comparison.',
                after='Use the preferred treatment in the next unseen explanation of an accumulated update. A tie favors the compact view; neither triggers a different explanation.')
if __name__=='__main__':
    (HERE/'assessment.json').write_text(json.dumps(assess(),indent=2,ensure_ascii=False)+'\n')
