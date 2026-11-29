"""Count first-figure reading failures separately from exact-command recovery."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABELS = {'clear':'Evidence Clear', 'harder':'Harder to Read', 'blocked':'Main Evidence Missing or Wrong',
          'absent':'No Figure'}


def read(path):
    return json.loads(path.read_bytes())


def usable_image(folder, record, default=None):
    first=record.get('firstFigure',{})
    name=first.get('path') or default
    if name is None:
        return None
    figure=folder/name
    if not figure.is_file():
        return None
    digest=sha256(figure.read_bytes()).hexdigest()
    if first.get('sha256',digest)!=digest:
        raise ValueError(f'The saved first figure changed: {figure}')
    return dict(path=figure.relative_to(ROOT).as_posix(),sha256=digest)


def audit():
    review=read(HERE/'first-figure-quality.json')
    pricing=read(ROOT/'evaluation/refinement/terra-quality-time/cost.json')
    uncached,cached,output=pricing['standardApiRatesPerMillion']['gpt-6.2-sol']
    costs={'full':[],'compact':[]}
    rows=[]
    for stage in review['stages']:
        folder=HERE/stage
        for pair in read(folder/'assessment.json')['pairs']:
            ident=pair['compact']['id']
            diagnosis=review['cases'][ident]
            entry=dict(id=ident,topic=pair['topic'],question=diagnosis['readerQuestion'],cause=diagnosis['cause'])
            for arm in ('full','compact','replay'):
                condition='compact' if arm=='replay' else arm
                name=f'{ident}--sol--{condition}'
                source=HERE/review['replay'] if arm=='replay' else folder
                record=read(source/(name+'.json'))
                if arm=='replay':
                    original=read(folder/(name+'.json'))
                    if (record['rawSha256']!=sha256(original['rawOutput'].encode()).hexdigest()
                            or record['status']!='complete'):
                        raise ValueError(f'{ident} does not have a verified exact replay.')
                level,note=diagnosis[arm]
                figure=usable_image(source,record,name+'.png' if arm=='replay' else None)
                if level not in LABELS or (level=='absent')!=(figure is None):
                    raise ValueError(f'{ident} {arm} severity conflicts with the saved figure.')
                entry[arm]=dict(level=level,note=note,figure=figure)
                if arm in costs:
                    usage=pair[arm]
                    if all(usage.get(field) is not None for field in ('inputTokens','cachedTokens','outputTokens')):
                        hit=usage['cachedTokens']
                        costs[arm].append((uncached*(usage['inputTokens']-hit)+cached*hit
                                           +output*usage['outputTokens'])/10000)
            rows.append(entry)
    if Counter(row['id'] for row in rows)!=Counter(review['cases'].keys()):
        raise ValueError('Expected one reviewed outcome for each paired topic.')
    counts={}
    for arm in ('full','compact','replay'):
        observed=Counter(row[arm]['level'] for row in rows)
        counts[arm]={level:observed[level] for level in LABELS}
    estimate={}
    for arm,attempts in costs.items():
        if len(attempts)==len(rows) and counts[arm]['clear']:
            estimate[arm]=round(sum(attempts)/counts[arm]['clear'],2)
    return dict(rows=rows,counts=counts,topics=len(rows),labels=LABELS,rendererRevision=review['rendererRevision'],
                estimatedApiCentsPerClearLiveFigure=estimate,rateDate=pricing['rateDate'])


def report_data():
    outcome=audit()
    topic=next(row for row in outcome['rows'] if row['id']=='feedback-delay-stability')
    examples=[]
    for arm,key in (('compact','Live Output'),('replay','Same Command Replayed')):
        path=topic[arm]['figure']['path']
        with Image.open(ROOT/path) as image:
            ratio=image.width/image.height
        examples.append(dict(key=key,path=path,aspectRatio=ratio))
    return dict(topics=outcome['topics'],counts=outcome['counts'],labels=outcome['labels'],
                examples=examples,feedbackExample='The original response already contained both trajectories.',
                tipping='Tipping produced no live figure. The current renderer displays the pivot and both torque directions, with one clipped formula.',
                readerLimit='These checks establish visible evidence. Slide polish remains a separate judgment.',
                decision='Prioritize the compact API and keep the full contract as the quality baseline.',
                next='Use severity by topic for the next blind first-figure comparison.')


if __name__=='__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2))
