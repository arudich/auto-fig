"""Standalone reference figure. Run with the project's Python."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from brackets import range_bracket
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Rectangle

values = [4, 9, 13, 18, 22, 27, 31, 35, 43, 48, 62, 68, 74, 85, 97]
target = 62
paper, ink, muted = '#ffffff', '#173347', '#485e6a'
teal, mint = '#006b64', '#d3eae4'
orange, cream = '#a44418', '#fff0da'
fig = Figure(figsize=(16,9), facecolor=paper)
ax = fig.add_axes([0,0,1,1], xlim=(0,1600), ylim=(900,0))
ax.axis('off')


def label(x,y,s,size, color=ink, weight='normal',align='left'):
    ax.text(x,y,s,ha=align,va='center',fontsize=size*.72,weight=weight,
            color=color,family='DejaVu Sans')


def box(x,y,w,h,fill,edge='none',lw=1):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=4',
                                facecolor=fill,edgecolor=edge,linewidth=lw))


def line(x1,y1,x2,y2,color):
    ax.plot([x1,x2],[y1,y2],color=color,lw=1)


label(56,66,'Binary Search Halves the Remaining Range',46,weight='bold')
box(1344,41,200,53,cream)
label(1444,68,'Find 62',29,orange,'bold','center')
line(56,123,1544,123,'#d6e1df')

left,step=164,62
label(56,178,'Binary Search',28,weight='bold')
label(325,178,'Start with all 15 sorted values',21,muted)
box(810,168,20,20,orange)
label(842,178,'Check the middle value',19)
lo,hi=0,len(values)-1
history=[]
while lo<=hi:
    mid=(lo+hi)//2
    history.append((lo,mid,hi))
    if values[mid]==target:
        break
    if values[mid]<target:
        lo=mid+1
    else:
        hi=mid-1
assert [values[mid] for _,mid,_ in history]==[35,68,48,62]
# Keep the search stages in one column; the comparison occupies a separate rail.
ax.add_patch(Rectangle((1140,153),404,688,facecolor='#f3f6f5',edgecolor='none'))
label(1172,201,'Search Cost',29,weight='bold')


def result(y, name, count, runtime):
    label(1172,y,name,23,weight='bold')
    box(1172,y+25,298,43,cream)
    label(1321,y+47,f'Found on check {count}',23,orange,'bold','center')
    for i in range(len(values)):
        box(1172+i*21,y+87,16,10,orange if i<count else '#d8e2e0')
    label(1172,y+135,'Worst-Case Time',18,muted)
    label(1172,y+175,runtime,37,ink,'bold')


for n,(lo,mid,hi) in enumerate(history):
    y=223+n*106
    val=values[mid]
    label(56,y+21,f'Check {n+1}',20,muted,'bold')
    # Center each active interval. Its width encodes how many candidates remain.
    start=left+(len(values)-(hi-lo+1))*step/2
    for i in range(lo,hi+1):
        x=start+(i-lo)*step
        keep=(val<target and i>mid) or (val>target and i<mid)
        fill,color=(orange,paper) if i==mid else (mint,teal) if keep else ('#edf0f1',muted)
        box(x,y,step-5,43,fill)
        label(x+(step-5)/2,y+21,str(values[i]),24,color,'bold','center')
    if val!=target:
        a,_,b=history[n+1]
        first,last=start+(a-lo)*step,start+(b-lo+1)*step-5
        range_bracket(ax,first,last,y+47,y+55,teal)
        relation='larger' if val<target else 'smaller'
        label((first+last)/2,y+76,f'{target} is {relation} than {val}',19,teal,'bold','center')

label(left+len(values)*step/2,620,'15 → 7 → 3 → 1 candidates',23,teal,'bold','center')
line(56,659,1090,659,'#d6e1df')
label(56,709,'Linear Search',28,weight='bold')
stop=values.index(target)
for i,v in enumerate(values):
    x=left+i*step
    box(x,750,step-5,43,orange if i==stop else '#d6e0e3' if i<stop else '#f1f4f4')
    label(x+(step-5)/2,771,str(v),22,paper if i==stop else ink if i<stop else muted,'bold','center')
if stop:
    first,last=left,left+stop*step-5
    range_bracket(ax,first,last,797,807,muted)
    label((first+last)/2,832,f'All {stop} checked before {target}',20,muted,'bold','center')
result(271,'Binary Search',len(history),'O(log n)')
line(1172,514,1512,514,'#cbd7d5')
result(564,'Linear Search',stop+1,'O(n)')
fig.savefig(Path(__file__).with_name('binary-search.png'),dpi=150)
