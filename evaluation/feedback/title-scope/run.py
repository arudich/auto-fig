import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'evaluation/refinement')]
from chains import attempt
from title_review import MODEL,review

def run():
    for i,c in enumerate(json.loads((HERE/'plan.json').read_text())['cases']):
        for arm in (('generic','lesson') if i%2==0 else ('lesson','generic')):
            folder=ROOT/'evaluation/refinement/runs'/(c['id']+'--title-scope-'+arm)
            folder.mkdir(exist_ok=True)
            def read_title(rec,path):
                answer=review(c['question'],c['title'],rec,rule=arm=='lesson')
                rec['review']=dict(answer,observation=answer['reason'])
            attempt(folder,'critic',dict(phase='critic',model=MODEL,headline=c['title'],objective=c['question']),read_title,False)

if __name__=='__main__':run()
