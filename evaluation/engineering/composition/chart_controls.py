"""Compare handwritten grid and fill geometry with the shared coordinate helpers."""
import argparse
from pathlib import Path
from controls import record_control


MANUAL_AXES = """
const f=fig.frame([86,52,865,301],data.x,data.y);
const [xmin,xmax]=data.x,[ymin,ymax]=data.y;
const neutral='#4f6472',grid='#dce5ec';
for(const tick of data.xTicks){
 const p=f.at(tick,ymin);fig.line(p,f.at(tick,ymax),grid,1);
 fig.text(p[0],368,tick,15,neutral);
}
for(const tick of data.yTicks){
 const p=f.at(xmin,tick);fig.line(p,f.at(xmax,tick),grid,1);
 fig.text(p[0]-8,p[1],tick,15,neutral,'end');
}
f.line([xmin,ymin],[xmax,ymin],neutral,1.5);f.line([xmin,ymin],[xmin,ymax],neutral,1.5);
fig.text(86,35,data.yLabel,17,'#263445','start'); fig.text(518.5,388,data.xLabel,17,'#263445');
"""

MANUAL_BAND = """
const curve=Array.from({length:513},(_,i)=>data.x[0]+(data.x[1]-data.x[0])*i/512);
f.path([...curve.map(x=>[x,Math.max(a(x),b(x))]),...curve.slice().reverse().map(x=>[x,Math.min(a(x),b(x))])],
       'none',colors.orange.fill,0);
"""


def figures():
    yield ('widening-measurement-interval','The Prediction Interval Widens With Time',
           dict(x=[0,10],y=[0,10],xTicks=[0,2,4,6,8,10],yTicks=[0,2,4,6,8,10],
                xLabel='Time (s)',yLabel='Predicted Distance (m)'),
           '''
const center=x=>3+.42*x, a=x=>center(x)+.5+.18*x, b=x=>center(x)-.5-.18*x;
''',
           '''
f.curve(center,0,10,colors.blue.ink);
fig.callout(f.at(7,center(7)),'Same Predicted Trend',colors.blue.ink);
fig.callout(f.at(9,a(9)),'Wider Interval',colors.orange.ink);
''')
    yield ('crossing-density-band','Two Densities Differ on Both Sides of Their Crossing',
           dict(x=[0,1],y=[0,2],xTicks=[0,.25,.5,.75,1],yTicks=[0,.5,1,1.5,2],
                xLabel='Position',yLabel='Probability Density'),
           '''
const a=x=>2*x, b=x=>2*(1-x);
''',
           '''
f.curve(a,0,1,colors.blue.ink);
f.curve(b,0,1,colors.teal.ink);
fig.callout(f.at(.82,a(.82)),'Density 2x',colors.blue.ink);
fig.callout(f.at(.18,b(.18)),'Density 2(1 − x)',colors.teal.ink);
''')


def generate(folder):
    folder.mkdir(parents=True,exist_ok=False)
    for ident,headline,data,common,marks in figures():
        manual=MANUAL_AXES+common+MANUAL_BAND+marks
        helper="const f=fig.axes([30,20,940,380],data);\n"+common+"""
f.band(a,b,data.x[0],data.x[1],colors.orange.fill);
"""+marks
        for arm,program in (('manual',manual),('axes-band',helper)):
            spec=dict(kind='vector',height=420,program=program,data=data)
            record_control(folder,ident,headline,arm,spec)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    generate(parser.parse_args().destination)
