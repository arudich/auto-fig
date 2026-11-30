"""Compare reviewer prose and findings on fixed images."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
import re
from time import perf_counter

from providers import DEFAULT_MODEL, stream_http
from visual_review import REVIEW_FORMAT, REVIEW_OUTPUT_LIMIT, instructions

from .kmeans_followup import HERE, ROOM, STUDY

ROOT = HERE.parents[1]
ROOMS = HERE.parent/'human/reader-rooms'
BASE = HERE/'batch-2-refinement/reviewer-v7/instructions.txt'


def length_check(review):
    def sentences(value):
        return [len(sentence.split()) for sentence in re.split(r'(?<=[.!?])\s+|\n',value) if sentence.strip()]

    fields = [(key,review.get(key,'')) for key in ('trace','observation','instruction','preserve')]
    fields.extend((key,value) for key,value in review.get('findings',{}).items())
    lengths = {key:sentences(value) for key,value in fields}
    return dict(words=sum(sum(s) for s in lengths.values()), longest=max((max(s,default=0) for s in lengths.values()),default=0),
                aboveLimit=sum(sum(n>(20 if key in ('instruction','preserve') else 25) for n in s)
                               for key,s in lengths.items()), lengths=lengths)


def run():
    room=json.loads((ROOMS/(ROOM+'.json')).read_text())
    control=json.loads((ROOMS/'data-advected-square-pulse.json').read_text())
    cases = {'first':(room,0),'edit':(room,1),'pulse-control':(control,5)}
    matrix = [('ste-review-4','first'),('ste-review-4','edit'),('ste-review-4','pulse-control'),
              ('plain-retry','edit')]
    contracts={'ste-review-4':instructions(),'plain-retry':BASE.read_text()}
    folder=STUDY/'review'
    folder.mkdir(parents=True,exist_ok=True)

    def trial(pair):
        arm,name=pair
        path=folder/f'{name}--{arm}.json'
        if path.exists():
            return
        source,index=cases[name]
        digest=source['revisions'][index]['sha']
        image=ROOMS/'images'/(digest+'.png')
        png=image.read_bytes()
        if sha256(png).hexdigest()!=digest:
            raise ValueError('Reviewer image differs from archived pixels.')
        prompt=json.dumps(dict(originalQuestion=source['originalObjective'],readerRequest=''),ensure_ascii=False)
        record=dict(id=name,model=DEFAULT_MODEL,condition=arm,commands=[],prompt=prompt,
                    reviewImage=str(image.relative_to(ROOT)),previewSha256=digest,
                    instructions=contracts[arm],responseFormat=REVIEW_FORMAT,
                    outputLimit=950 if arm=='plain-retry' else REVIEW_OUTPUT_LIMIT)
        parts=[]
        start=perf_counter()
        try:
            with closing(stream_http('direct',prompt,lambda u:record.update(usage=u),model=DEFAULT_MODEL,
                                     preview_png=png,instructions_override=contracts[arm],output_limit=record['outputLimit'],
                                     text_format=REVIEW_FORMAT,time_limit=100)) as stream:
                parts.extend(stream)
            answer=json.loads(''.join(parts))
            if (answer.get('decision') not in ('revise','finish')
                    or set(answer.get('findings',{})) != set(REVIEW_FORMAT['schema']['properties']['findings']['required'])):
                raise ValueError('Incomplete reviewer response.')
            record.update(review=answer,language=length_check(answer),status='complete')
        except Exception as error:
            record.update(status='failed',error=str(error))
        record.update(raw=''.join(parts),elapsedMs=round(1000*(perf_counter()-start)))
        path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
        print(path.stem,record['status'],record.get('error',''),flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(trial,matrix))


if __name__=='__main__':
    run()
