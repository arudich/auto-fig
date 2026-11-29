"""Archive exact content placed in successive rows or a chart with a side stack."""
import argparse
from pathlib import Path
from controls import record_control


def extrapolation():
    roles={'sample':['blue','Computed Estimate'],'limit':['teal','Extrapolated Limit']}
    plot=dict(kind='frames',title='Project the Estimates to Step Size Zero',
              x='Squared Step Size',y='Computed Estimate',equal=False,limits=[0,.295,1.955,2.245],
              functions={'model':'2+0.7*x'},points={
                  'S1':['model',.25,'@sample'],'S2':['model',.0625,'@sample'],
                  'S3':['model',.015625,'@sample'],'Limit':['model',0,'@limit']},
              base=[['curve',['model',[0,.29]],'Linear Leading Error','@sample']],
              frames=[{'focus':['Limit'],'unlabeled':['S1','S2','S3']}])
    data=dict(kind='matrix',title='Read the Three Computed Values',cols=['Step h','Estimate'],
              values=[[.5,[2.175,'@sample']],[.25,[2.04375,'@sample']],[.125,[2.01094,'@sample']]])
    result=dict(kind='steps',style='results',title='Take the Intercept',
                items=[['Estimated Limit','2.000','@limit',r'$[4(2.04375)-2.175]/3$']])
    return 'layout-extrapolation','Extrapolation Removes the Leading Error Term',roles,dict(main=plot,input=data,result=result)


def binocular():
    roles={'near':['orange','Near Point'],'far':['blue','Far Point']}
    plot=dict(kind='frames',title='Project Each Point Into Both Cameras',
              x='Horizontal Position',y='Depth',equal=False,limits=[-1.5,1.5,-.2,5.0],
              points={'Left Camera':[-1,0],'Right Camera':[1,0],'Near':[0,2,'@near'],
                      'Far':[0,4,'@far']},
              base=[['line',['Left Camera','Near'],'','@near'],['line',['Right Camera','Near'],'','@near'],
                    ['line',['Left Camera','Far'],'','@far'],['line',['Right Camera','Far'],'','@far'],
                    ['guide',[[-1.36,1],[1.36,1]],'Projection Distance 1'],
                    ['points',[[-.75,1],[.75,1]],'','@far'],
                    ['points',[[-.5,1],[.5,1]],'','@near']],
              frames=[{}])
    data=dict(kind='matrix',title='Compare Offsets From Each Camera',
              cols=['Left','Right','Disparity'],rows=['Near','Far'],
              values=[[[.5,'@near'],[-.5,'@near'],[1,'@near']],
                      [[.25,'@far'],[-.25,'@far'],[.5,'@far']]])
    result=dict(kind='steps',style='results',title='Read Depth From the Shift',
                items=[['Double the Depth','Half the Shift','@far','Camera separation and projection distance are fixed.']])
    return 'layout-binocular','Nearer Points Shift Farther Between Cameras',roles,dict(main=plot,input=data,result=result)


def generate(folder):
    folder.mkdir(parents=True,exist_ok=False)
    for builder in (extrapolation,binocular):
        ident,headline,roles,blocks=builder()
        columns=['main',['input','result']]
        for arm,rows in (('rows',['main',['input','result']]),('stack',[columns]),
                         ('weighted',[{'columns':columns,'widths':[2,1]}])):
            spec=dict(kind='composition',rows=rows,roles=roles,blocks=blocks)
            record_control(folder,ident,headline,arm,spec)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    generate(parser.parse_args().destination)
