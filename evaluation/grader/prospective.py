"""Join sealed shadow preferences to later explicit reader choices at exact image hashes."""
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys
import json

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import review_studio

def compare(queue, rooms=None):
    result=[]
    for item in queue:
        room=review_studio.get(item['room']) if rooms is None else rooms[item['room']]
        by_id={r['id']:r for r in room['revisions']}
        a,b=(image['sha256'] for image in item['images'])
        current=None
        for event in room['feedback']:
            if event['kind']!='preference' or not item.get('sealedAt'):continue
            written=datetime.fromisoformat(event['created'])
            if written.tzinfo is None:written=written.replace(tzinfo=timezone.utc)
            if written<=datetime.fromisoformat(item['sealedAt']):continue
            child=by_id[event['revision']]
            parent=by_id[child['parent']]
            if (parent['sha'],child['sha'])==(a,b):
                current=event
        choice=({'current':'after','parent':'before','tie':'tie','clear':None}[current['value']] if current else None)
        prediction=item['shadowPreference']
        result.append(dict(room=item['room'],hashes=[a,b],sealedPrediction=prediction,readerChoice=choice,
                           event=current['id'] if current else None,
                           result='awaiting reader' if choice is None else 'abstain' if prediction is None else
                           'reader tie' if choice=='tie' else 'match' if prediction==choice else 'reverse'))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('queue',type=Path)
    args=p.parse_args()
    print(json.dumps(compare(json.loads(args.queue.read_text())),indent=2))
