"""Replay unchanged drafts and render compact recodes of the reviewed data cases."""

import json
from pathlib import Path

from export_trial import export
from figures import render
from xml.etree import ElementTree as ET

from . import load_case

HERE = Path(__file__).resolve().parent
STUDY = HERE / 'refinement'
ROOMS = HERE.parent / 'human' / 'reader-rooms'
CASES = {
    'old-faithful-density': (549, 'Two Peaks in the Old Faithful Density'),
    'crossing-chirps': (652, 'Two Frequency Sweeps Cross'),
    'kmeans-3d-trajectory': (635, 'K-Means Assignments and Centers Change Together')
}


def run():
    results = []
    for name,(height,headline) in CASES.items():
        room = json.loads((ROOMS / ('data-'+name+'.json')).read_bytes())
        _,dataset,digest = load_case(name)
        for arm in ('exact-replay','compact-recode'):
            folder=STUDY / arm
            folder.mkdir(exist_ok=True)
            out=folder / (name+'.json')
            source=room['revisions'][0 if arm=='exact-replay' else -1]
            spec=source['scene'][0]
            if arm=='compact-recode':
                program=(STUDY / 'compact' / (name+'.js')).read_text().strip()
                spec=dict(op='panel',kind='vector',id='main',headline=headline,height=height,
                          program=program,data={'dataset':dataset})
            record=dict(id=name,model='local',mode='local',condition=arm,commands=[spec],
                        datasetSha256=digest,sourceImageSha256=source['sha'],layout={})
            try:
                export(record,out.with_suffix('.png'),layout=record['layout'],stroke_audit=True)
                record['status']='complete'
                art=ET.fromstring(render(spec))
                record['imageMarks']=len(art.findall('.//{*}image'))
            except (ValueError,RuntimeError) as error:
                record.update(status='failed',error=str(error))
            out.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
            results.append(dict(case=name,arm=arm,sourceBytes=len(source['scene'][0]['program'].encode()),
                                programBytes=len(spec['program'].encode()),layout=record['layout'],
                                status=record['status'],error=record.get('error')))
            p=record['layout'].get('panels',[{}])[0]
            print(name,arm,record['status'],len(spec['program'].encode()),p.get('covered',[]),
                  p.get('strokeLabelRisks',[]),p.get('overlaps',[]),record.get('error',''),flush=True)
    (STUDY / 'library-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    run()
