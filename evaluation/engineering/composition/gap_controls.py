"""Compare manually annotated gaps with gaps computed from the same endpoints."""
import argparse
from pathlib import Path

from controls import record_control


def reservoir():
    return dict(
        id='reservoir-pressure', headline='Pressure Reserve Is the Gap Between Heads',
        axes=dict(x='Location Along the Tank', y='Pressure Head (m)', limits=[0,10,0,7]),
        measured='Current', reference='Minimum', a=(4,5.5), b=(4,2.0),
        shifted=((4.2,5.5),(4.2,2.0)), group='Reserve', difference=3.5, units='m',
        lines=[['guide',[[.7,2],[9.3,2]],'Required Pressure','neutral'],
               ['line',[[.7,5.5],[9.3,5.5]],'Available Pressure','@value']])


def timer():
    return dict(
        id='timer-phase', headline='Measure the Time Remaining Until the Deadline',
        axes=dict(x='Clock Time (ms)', limits=[0,10,0,5]),
        measured='Received', reference='Deadline', a=(4.6,2.3), b=(7.1,2.3),
        shifted=((4.6,2.05),(7.1,2.05)), group='Time Left', difference=2.5, units='ms',
        lines=[['guide',[[7.1,.5],[7.1,4.3]],'','neutral'],
               ['line',[[2,2.3],[4.6,2.3]],'Active Window','@value']])


def draw_case(folder, sample):
    point_a, point_b = sample['measured'], sample['reference']
    point_a2, point_b2 = sample['shifted']
    group = sample['group']
    value = sample['difference']
    points = {point_a: [*sample['a'],'@value'], point_b: [*sample['b'],'neutral']}
    roles = {'value':['blue',point_a], 'distance':['teal',group]}
    cases = {
        'manual': [['guide',[point_a,point_a2],'','@distance'],
                   ['guide',[point_b,point_b2],'','@distance'],
                   ['span',[point_a2,point_b2],f'{group} {value}','@distance']],
        'computed': [['gap',[point_a,point_b],group,'@distance']],
    }
    table = dict(kind='steps', style='results', title='Read the Margin',
                 items=[[group, f"{value:g} {sample['units']}", '@distance']])
    for arm, marks in cases.items():
        chart = dict(kind='frames', title='Locate the Two Values', equal=False, **sample['axes'],
                     points=points, base=[*sample['lines'],*marks], frames=[{}])
        contents = dict(kind='composition',rows=[['chart','margin']],roles=roles,
                        blocks={'chart':chart,'margin':table})
        record_control(folder, sample['id'], sample['headline'], arm, contents)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=False)
    for case in (reservoir, timer):
        draw_case(args.folder,case())
