"""Express the reviewed fan example using one trace and native state tracks."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from export_trial import export
from trial import measure


def example():
    source=HERE/'fresh-transfer/hysteresis-switching--sol--full.json'
    original=json.loads(source.read_text())
    match=re.search(r'const T=(\[[0-9,]+\]), lo=(\d+), mid=(\d+), hi=(\d+);',original['commands'][0]['program'])
    readings=json.loads(match[1])
    low,mid,high=map(int,match.groups()[1:])
    prior=False
    single=[]
    hysteresis=[]
    for temp in readings:
        single.append('ON' if temp>=mid else 'OFF')
        if temp>=high:
            prior=True
        elif temp<=low:
            prior=False
        hysteresis.append('ON' if prior else 'OFF')
    keys=[f'Sample{i}' for i in range(1,len(readings)+1)]
    points={key:[i,temp,'purple' if i in (2,6) else 'black']
            for i,(key,temp) in enumerate(zip(keys,readings),1)}
    left,right=.5,len(keys)+.5
    marks=[['area',[[left,low],[right,low],[right,high],[left,high]],'','teal'],
           ['path',keys,None,'black'],
           *[['guide',[[left,t],[right,t]],label,tone] for t,label,tone in (
               (high,'52 °C · Switch ON','teal'),(mid,'50 °C · Single Cutoff','blue'),
               (low,'48 °C · Switch OFF','teal'))]]
    tracks=[dict(label=label,at=keys,states=states,colors={'ON':tone,'OFF':'neutral'})
            for label,states,tone in [('Single Cutoff',single,'blue'),('With Hysteresis',hysteresis,'teal')]]
    panel=dict(op='panel',id='main',kind='frames',headline='Hysteresis Keeps the Fan From Chattering',
               setup='One temperature sequence. Both controllers start OFF.', limits=[left,right,46.1,53],
               x='Sample Number',y='Temperature (°C)',points=points,base=marks,
               frames=[dict(tracks=tracks,focus=[keys[1],keys[5]],unlabeled=keys)],
               footer='Same 49 °C reading, different results. Step 2 stays OFF. Step 6 stays ON after the rise to 52 °C.')
    return original,panel,source.name


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'shared-tracks-example')
    args=parser.parse_args()
    original,panel,source=example()
    folder=args.output
    folder.mkdir(exist_ok=True)
    name='hysteresis-switching--local--tracks'
    record=dict(id='hysteresis-switching',mode='offline',model='gpt-6.2-sol',
                replayLabel='Local Native Conversion',sourceBatch='semantic-frames/fresh-transfer',
                source=source,commands=[],layout={})
    raw=lambda obj:json.dumps(obj,ensure_ascii=False,separators=(',',':'))
    record['originalBytes']=len(raw(original['commands'][0]).encode())
    record['nativeBytes']=len(raw(panel).encode())
    measure([raw(panel)],record)
    export(record,folder/(name+'.png'),layout=record['layout'])
    (folder/(name+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(record['originalBytes'],record['nativeBytes'],record['layout'])
