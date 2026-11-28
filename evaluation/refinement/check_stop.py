"""Compare two successive edits in both orders to check whether to stop early."""
import argparse
from chains import HERE, ROOT, read, deadline, paired_review

def check(room):
    folder=HERE/'runs'/room
    chain=read(folder/'chain.json')
    if len(chain['stages'])!=3:raise ValueError('This check compares the first and second edits.')
    cases=[dict(id=s['id'],path=s['image'],sha256=s['sha']) for s in chain['stages'][1:]]
    rubric=(ROOT/'evaluation/grader/standalone.txt').read_text()+'\nAssess both against this original reader question: '+chain['originalObjective']
    for order in [cases,cases[::-1]]:
        path=folder/('comparison-step-'+order[0]['id']+'.json')
        if not path.exists():
            with deadline(125):paired_review(order,rubric,path,readiness=True,model='terra')
        d=read(path)
        if d['imageSha256']!=[c['sha256'] for c in order]:raise ValueError('Middle-step comparison inputs changed')
        print(d['status'],d.get('review',{}).get('choice'),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('room',choices=sorted(p.parent.name for p in (HERE/'runs').glob('*/chain.json')))
    check(parser.parse_args().room)
