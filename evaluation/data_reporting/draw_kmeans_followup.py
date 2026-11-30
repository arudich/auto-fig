"""Run matched Sol first drafts with a frozen earlier and current drawing guide."""
import argparse
from contextlib import closing
from hashlib import sha256
import json

from evaluation.refinement.chains import attempt, scene_after
from export_trial import export
from harness import for_turn
from providers import DEFAULT_MODEL, stream_http
from trial import measure

from . import drawer_context, load_case
from .kmeans_followup import STUDY

CASES = ('kmeans-3d-trajectory','reliability-with-censoring')


def run(arm, topics):
    folder = STUDY/'draw'/arm
    folder.mkdir(parents=True,exist_ok=True)

    def one(topic):
        case,dataset,digest=load_case(topic)
        context=drawer_context(case,dataset,[],[],case['prompt'])
        contract=for_turn(context)
        if arm=='updated':
            baseline=next((STUDY/'draw/baseline').glob(topic+'-attempt-1.json'))
            prior=json.loads(baseline.read_text())
            if prior['contextSha256']!=sha256(context.encode()).hexdigest():
                raise ValueError('Use the identical drawing prompt and data in both arms.')

        def request(record,path):
            parts=[]
            with closing(stream_http('direct',context,lambda usage:record.update(usage=usage),
                                      model=DEFAULT_MODEL,instructions_override=contract,time_limit=115)) as stream:
                def captured():
                    for part in stream:
                        parts.append(part)
                        yield part
                response=captured()
                try:
                    measure(response,record,dataset=dataset)
                except (ValueError,KeyError,TypeError,IndexError):
                    for _ in response:
                        pass
                    raise
                finally:
                    record['rawOutput']=''.join(parts)
            record['layout']={}
            export(dict(commands=scene_after([],record['commands'])),path.with_suffix('.png'),
                   layout=record['layout'],stroke_audit=True)

        attempt(folder,topic,dict(topic=topic,model=DEFAULT_MODEL,condition=arm,
                                  passage=case['prompt'],datasetSha256=digest,
                                  contextSha256=sha256(context.encode()).hexdigest(),
                                  instructions=contract,commands=[]),request,True)

    for topic in topics:
        one(topic)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arm',choices=('baseline','updated'))
    parser.add_argument('--case',choices=CASES)
    args=parser.parse_args()
    run(args.arm,[args.case] if args.case else CASES)
