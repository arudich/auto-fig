"""Join sealed pixel-only reads to human decisions locally."""
import json
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def summarize():
    config = json.loads((HERE/'calibration.json').read_text())
    findings = {}
    for model in ('luna','terra','sol'):
        reads = {}
        matrix = Counter()
        times, tokens = [], []
        errors = []
        families = {}
        for case in config['figures']:
            path = HERE/'runs'/f"{case['id']}--{model}.json"
            if not path.exists():
                errors.append([case['id'],'missing'])
                continue
            run = json.loads(path.read_text())
            if run['imageSha256'] != case['sha256'] or run['rubricSha256'] != config['rubricSha256']:
                raise ValueError('Incompatible review '+str(path))
            offline = HERE/'recoveries'/path.name
            if run['status']=='failed' and offline.exists():
                replay=json.loads(offline.read_text())
                if (replay['source'],replay['imageSha256'],replay['rubricSha256']) != (path.name,case['sha256'],config['rubricSha256']):
                    raise ValueError('Incompatible offline recovery')
                run=dict(run,review=replay['review'],status=replay['status'])
            if run['status'] != 'complete':
                errors.append([case['id'],run['status']])
                continue
            ratings = {k:v['score'] for k,v in run['review']['ratings'].items()}
            ready = min(ratings.values()) >= 2 and ratings['mechanism'] == ratings['evidence'] == 3
            reads[case['id']] = dict(total=sum(ratings.values()),ready=ready,ratings=ratings)
            families.setdefault(case['family'],[]).append(case['id'])
            human = case['humanSlideReady']
            if human is not None:
                matrix[('true' if ready == human else 'false') + ('Positive' if ready else 'Negative')] += 1
            times.append(run['elapsedMs'])
            if run.get('usage',{}).get('total_tokens') is not None:
                tokens.append(run['usage']['total_tokens'])
        ranks = {}
        for family, winner in config['preferred'].items():
            if len(families.get(family,[])) != 2:
                continue
            other = next(i for i in families[family] if i != winner)
            delta = reads[winner]['total'] - reads[other]['total']
            ranks[family] = dict(humanChoice=winner,delta=delta,
                                 result='agrees' if delta>0 else 'reversed' if delta<0 else 'tie')
        findings[model] = dict(cases=reads,confusion={k:matrix[k] for k in ('truePositive','trueNegative','falsePositive','falseNegative')},
                               ranking=ranks,errors=errors,medianSeconds=round(median(times)/1000,2) if times else None,
                               totalTokens=sum(tokens) if len(tokens)==len(times) and times else None)
    return findings


def paired_findings():
    config=json.loads((HERE/'calibration.json').read_text())
    rows={}
    for family,preferred in config['preferred'].items():
        cases=[c['id'] for c in config['figures'] if c['family']==family]
        votes=[]
        for order in (cases,cases[::-1]):
            path=HERE/'pairs'/('--'.join(order)+'.json')
            if not path.exists():
                continue
            run=json.loads(path.read_text())
            if run['status']!='complete':
                continue
            choice=run['review']['choice']
            winner='tie' if choice=='tie' else order['AB'.index(choice)]
            votes.append(winner)
        result='incomplete'
        if len(votes)==2:
            result=('order-sensitive' if votes[0]!=votes[1] else 'agrees' if votes[0]==preferred
                    else 'tie' if votes[0]=='tie' else 'reversed')
        rows[family]=dict(votes=votes,result=result)
    return rows


if __name__=='__main__':
    print(json.dumps(dict(single=summarize(),paired=paired_findings()),indent=2))
