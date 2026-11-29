"""Re-render archived drawings and measure compact recodes without inference."""

import json
from pathlib import Path

from export_trial import export
from . import load_case

BASE = Path(__file__).resolve().parent
STUDY = BASE/'batch-2-refinement'
ROOMS = BASE.parent/'human'/'reader-rooms'


def run(destination=STUDY):
    destination.mkdir(parents=True,exist_ok=True)
    results=[]
    for name,height in json.loads((STUDY/'plan.json').read_bytes())['library']:
        _,data,digest=load_case(name)
        room=json.loads((ROOMS/f'data-{name}.json').read_bytes())
        first,accepted=room['revisions'][0],room['revisions'][-1]
        original=first['scene'][0]
        code=(STUDY/'compact'/f'{name}.js').read_text().strip()
        compact=dict(op='panel',kind='vector',id='main',headline=accepted['scene'][0]['headline'],
                     height=height,program=code,data={'dataset':data})
        for arm,source,panel in [('exact-command',first,original),('compact-recode',accepted,compact)]:
            out=destination/arm/f'{name}.json'
            out.parent.mkdir(exist_ok=True)
            r=dict(id=name,model='local',mode='local',condition=arm,commands=[panel],
                   sourceImageSha256=source['sha'],datasetSha256=digest,layout={})
            try:
                export(r,out.with_suffix('.png'),layout=r['layout'],stroke_audit=True)
                r['status']='complete'
            except (ValueError,RuntimeError) as error:
                r.update(status='failed',error=str(error))
            out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
            sample=dict(topic=name,arm=arm,status=r['status'],exactSourceBytes=len(source['scene'][0]['program'].encode()),
                        bytes=len(panel['program'].encode()),layout=r['layout'])
            results.append(sample)
            print(name,arm,sample['bytes'],r.get('error') or [
                {k:v for k,v in p.items() if k in ('clipped','overlaps','covered','strokeLabelRisks')}
                for p in r['layout']['panels']],flush=True)
    (destination/'library-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=STUDY)
    run(parser.parse_args().out)
