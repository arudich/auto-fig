"""Hand-drawn reference. Regenerate SVG and 2× PNG with the project Python."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from layers3d import draw_layers
import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Rectangle

OUT=Path(__file__).resolve().parent
mpl.rcParams.update({'font.family':'DejaVu Sans','svg.fonttype':'path','svg.hashsalt':'autofig-octree'})
fig=Figure(figsize=(16,9),facecolor='white')
ax=fig.add_axes([0,0,1,1],xlim=(0,1600),ylim=(900,0),aspect='equal')
ax.axis('off')
ink='#172e3d'; muted='#4f6472'; faint='#cbd6db'; cool='#718797'
teal='#006d66'; pale='#e5f4ef'; amber='#af570e'; honey='#fff0d3'
P={'A':(.26,.69,.20),'B':(.64,.80,.20),'C':(.66,.19,.20),'D':(.85,.37,.20)}
Q=(.58,.73,.14,.71,.88,.27)

def label(x,y,value,size=15,col=ink,weight='normal',align='left',family='DejaVu Sans'):
    ax.text(x,y,value,fontsize=size*.72,ha=align,va='center',color=col,weight=weight,
            family=family,zorder=9)

def line(xs,ys,c=faint,lw=1.2,ls='-',z=3):
    ax.plot(xs,ys,color=c,lw=lw,ls=ls,zorder=z,solid_capstyle='round')

def rect(x,y,w,h,fc='none',ec='none',lw=1,ls='-',z=2):
    ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw,ls=ls,zorder=z))

def dot(x,y,r,fc,ec='none',lw=1):
    ax.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=lw,zorder=8))

blue='#354e84'; ice='#eaf0fb'
root=(.15,.07,.10,.96,.94,.30)
gap=(.41,.48,.14,.54,.59,.27)
groups=[('AB',teal,pale),('CD',blue,ice)]

def bound(ids):
    xs,ys,zs=zip(*(P[k] for k in ids))
    return min(xs)-.055,min(ys)-.06,min(zs)-.04,max(xs)+.055,max(ys)+.06,max(zs)+.04

def overlaps(a,b):
    return all(a[i]<=b[i+3] and b[i]<=a[i+3] for i in range(3))

def slot(p,origin=(0,0,0),edge=1):
    x,y,z=[v>=o+edge/2 for v,o in zip(p,origin)]
    return int(x)+2*int(not y)+4*int(z)

assert overlaps(root,gap) and not any(overlaps(bound(ids),gap) for ids,_,_ in groups)
assert [overlaps(bound(ids),Q) for ids,_,_ in groups]==[True,False]
assert [slot(p) for p in P.values()]==[0,1,3,3]
assert [slot(P[k],(.5,0,0),.5) for k in 'CD']==[2,1]
assert [k for k,p in P.items() if all(Q[i]<=p[i]<=Q[i+3] for i in range(3))]==['B']

def world(x,top,octree=False):
    S=232
    def px(u):return x+u*S
    def py(v):return top+(1-v)*S
    def box(b,**kw):rect(px(b[0]),py(b[4]),(b[3]-b[0])*S,(b[4]-b[1])*S,**kw)
    rect(x,top,S,S,'#fafcfc',faint,1.25)
    if octree:
        box((.5,.5,0,1,1,.5),fc=pale)
        line([px(.5)]*2,[top,top+S],cool,1.4);line([x,x+S],[py(.5)]*2,cool,1.4)
        line([px(.75)]*2,[py(0),py(.5)],cool,1.1);line([px(.5),px(1)],[py(.25)]*2,cool,1.1)
        for u,v,s in [(.04,.94,'0'),(.54,.94,'1'),(.04,.44,'2'),(.54,.44,'3')]:
            label(px(u),py(v),s,17,muted,'bold')
    else:
        box(root,ec=cool,lw=1.15,ls=(0,(4,3)))
        for ids,color,fill in groups:box(bound(ids),fc=fill,ec=color,lw=1.8)
        box(gap,fc='white',ec=amber,lw=1.8,ls=(0,(3,2)))
        label(px(.56),py(.53),'G',18,amber,'bold')
    box(Q,fc=honey,ec=amber,lw=1.8)
    label(px(.735),py(.85),'Q',18,amber,'bold')
    for k,(u,v,_) in P.items():
        c=teal if k in 'AB' else blue
        dot(px(u),py(v),5,c,'white',.8)
        dx,dy={'A':(8,-6),'B':(7,-5),'C':(8,-6),'D':(-18,2)}[k]
        label(px(u)+dx,py(v)+dy,k,18,c,'bold')

def node(x,y,w,title,value,color,fill):
    rect(x,y,w,57,fill,color,1.2)
    label(x+w/2,y+16,title,16,color,'bold',align='center')
    label(x+w/2,y+40,value,20,color,'bold',align='center')

def tag(x,y,letter,dashed=False):
    rect(x,y-15,36,30,'white' if dashed else honey,amber,1.5,(0,(3,2)) if dashed else '-')
    label(x+18,y,letter,18,amber,'bold',align='center')

title='A BVH Groups Objects. An Octree Divides Space.'
label(48,53,title,48,ink,'bold')
rect(50,97,1500,56,'#eff4f5')
label(73,125,'Find the Points Inside Each Search Box',23,ink,'bold')
dot(624,125,6,teal);label(640,125,'A, B',21,teal,'bold')
dot(715,125,6,blue);label(731,125,'C, D',21,blue,'bold')
label(794,125,'= stored points',20,ink,'semibold')
tag(1059,125,'Q');tag(1105,125,'G',True)
label(1155,125,'= two example searches',20,ink,'semibold')

label(52,196,'Bounding Volume',29,ink,'bold');label(52,234,'Hierarchy (BVH)',29,ink,'bold')
label(52,284,'Enclose each pair',22,ink,'semibold')
node(52,309,90,'Group','A, B',teal,pale);node(155,309,90,'Group','C, D',blue,ice)
label(52,398,'One outer box encloses',21,ink,'semibold');label(52,426,'both group boxes.',21,ink,'semibold')
label(370,192,'Group Bounds',22,ink,'bold')
world(369,215)
label(672,192,'Bounds and Point Lists',22,ink,'bold')
node(785,226,138,'Outer box','2 children',muted,'#f1f5f6')
line([854,854],[283,305],cool,1.4)
for x,c in [(755,teal),(956,blue)]:
    line([854,x,x],[305,305,328],c,1.4)
node(680,328,150,'Point list','A, B',teal,pale)
node(881,328,150,'Point list','C, D',blue,ice)
label(755,413,'Q overlaps',19,amber,'bold',align='center')
label(956,413,'Q misses',19,amber,'bold',align='center')
label(1102,192,'Two Searches, Two Outcomes',22,ink,'bold')
tag(1103,240,'Q');label(1154,240,'Overlaps the A, B box',21,ink,'bold')
label(1154,274,'Test A and B. Return B.',21,teal,'bold')
tag(1103,340,'G',True);label(1154,340,'In the gap between boxes',21,ink,'bold')
label(1154,375,'Both child boxes miss.',20,ink,'semibold')
label(1154,405,'Zero point tests. Return empty.',20,ink,'bold')
line([50,1550],[477,477],faint,1.5)

label(52,526,'Octree',33,ink,'bold')
label(52,578,'Split the cube along',22,ink,'semibold')
label(52,608,'three axes (X, Y, Z).',22,ink,'bold')
label(52,661,'Each split makes eight',21,ink,'semibold');label(52,689,'equal cells. Split again',21,ink,'semibold')
label(52,717,'if it holds two points.',21,ink,'semibold')
label(370,525,'Lower Layer From Above',20,ink,'bold')
world(369,548,True)
label(484,803,'X →    Y ↑',17,muted,'bold',align='center')
label(708,525,'Eight Cells in 3D',22,ink,'bold')
sub=fig.add_axes([.439,.115,.211,.296])
draw_layers(sub,[[['0 · A','1 · B'],['2 · –','3 · split']],[['4','5'],['6','7']]],
            {'teal':(pale,teal),'neutral':('#f3f6f8',ink)},[0,0,1],label_size=13)
label(1103,563,'Upper four cells',22,ink,'bold')
label(1103,593,'All empty in this scene.',20,muted,'semibold')
label(1103,653,'Lower four cells',22,ink,'bold')
label(1103,686,'Cell 3 splits to separate C and D.',20,ink,'semibold')
tag(1103,743,'Q');label(1153,743,'Fits inside cell 1. Test only B.',20,ink,'bold')
label(1153,775,'One point test. Return B.',20,teal,'bold')
rect(0,839,1600,61,'#eef4f3')
label(52,869,'Typical Uses',22,teal,'bold')
label(267,869,'BVH',22,ink,'bold');label(335,869,'Ray hits on a triangle mesh',22,ink,'semibold')
label(852,869,'Octree',22,ink,'bold');label(948,869,'Mapping free and occupied space',22,ink,'semibold')
fig.savefig(OUT/'octree-and-bvh.svg',format='svg',metadata={'Date':None,'Title':title})
fig.savefig(OUT/'octree-and-bvh.png',dpi=180)
