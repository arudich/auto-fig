import argparse
from pathlib import Path
from fixtures import HERE,ROOT,SOURCE,QUESTION
from evaluation.refinement.chains import attempt,digest
import visual_review
EXTRA='Independently derive one visible consequence of the central mathematical claim. Compare that prediction to the specific marks in the picture. Distinguish a contradiction from missing evidence. Say what agrees when the relationship checks out.'
def run(model,extra):
    order=[('alpha',SOURCE),('beta',HERE/'directions.json')]
    if model!=visual_review.MODEL:order.reverse()
    for key,path in order:
        img=path.with_suffix('.png')
        folder=ROOT/'evaluation/refinement/runs'/('direction-'+key+'--'+model.split('-')[-1]+('-predict' if extra else '-production'))
        folder.mkdir(exist_ok=True)
        rubric=visual_review.instructions()+ ('\n'+EXTRA if extra else '')
        def read(record,_):
            record['review']=visual_review.review(QUESTION,img.read_bytes(),'',record,rubric=rubric,model=model)
        attempt(folder,'critic',dict(phase='critic',model=model,image=str(img.relative_to(ROOT)),imageSha256=digest(img)),read,False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',choices=visual_review.MODELS,required=True);p.add_argument('--extra',action='store_true');a=p.parse_args();run(a.model,a.extra)
