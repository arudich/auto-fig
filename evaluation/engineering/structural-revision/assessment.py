"""Join the current export and matched pilot. Human acceptance stays with its precise revision."""
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from review_studio import edit_extent

def data():
    room=json.loads((ROOT/'evaluation/human/reader-rooms/pulse-alignment.json').read_bytes())
    versions={r['id']:r for r in room['revisions']}
    accepted=versions['381a4f72-ac04-4a3a-a27d-1a600ff98559']
    labels=[e for e in room['feedback'] if e['revision']==accepted['id'] and e['kind']=='decision']
    assert labels[-1]['value']=='slide-ready'
    cases=[]
    for path in sorted((ROOT/'evaluation/refinement/runs').glob('*--structural-*/draw-attempt-1.json')):
        rec=json.loads(path.read_bytes())
        folder=path.parent
        critic_path=(folder/'critic-attempt-1.json') if 'criticRecord' not in rec else ROOT/rec['criticRecord']
        critic=json.loads(critic_path.read_bytes())
        assert critic['imageSha256']==rec['parentSha256']
        extent=edit_extent(rec['context']['scene'],rec['sceneAfter'])
        cases.append(dict(case=rec['id'],arm=folder.name.split('--structural-')[1],drawer=rec['model'],
                          critic=critic['model'],critique=critic['review']['instruction'],scope=extent,
                          status=rec['status'],error=rec.get('error'),firstMs=rec.get('firstRenderedPanelMs'),
                          figure=str(path.with_suffix('.png').relative_to(ROOT)) if path.with_suffix('.png').exists() else None,
                          record=str(path.relative_to(ROOT))))
    shot=HERE/'pulse--luna--replay.png'
    return dict(draws=cases,examples=[dict(key='Recovered Luna revision',path=str(shot.relative_to(ROOT)))],
                recoveredRedesign=dict(path='evaluation/engineering/structural-revision/lbfgs--luna--inspection.png',
                    change='Offline native-arrow replay of an actual failed Luna draft. Shows stored pairs, backward pass, scaling, forward pass and resulting vector.',
                    defect='The current point is drawn at the center of every loss contour although the stated gradient is (3,18). The picture puts the search at a stationary point. The comparison with steepest descent was also lost.'),
                historicalAccepted=accepted['id'],historicalDecision=labels[-1]['id'],
                scope='Two previously exposed development prompts; editorial usefulness judged by inspection, with no human verdict on these candidates.',
                observed='On the same Luna advice, both Luna and Sol changed only the subtitle. With Sol advice Luna also changed three section headings. The fresh run ended partial. Its exact stream finished on a local replay after the duplicate edit fix.',
                limit='The recovered figure has short action labels. It adds no geometry and does not establish broad redesign ability. Three L-BFGS draws yielded no new image, including a proposed two-loop recursion diagram.',
                next='Test whether an edit teaches the missing relation on a new subject before automatically applying reviewer suggestions.')
if __name__=='__main__':
    (HERE/'assessment.json').write_text(json.dumps(data(),indent=2,ensure_ascii=False)+'\n')
