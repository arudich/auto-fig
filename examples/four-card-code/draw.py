"""Hand-authored reference and exhaustive check of the balanced-case strategy."""
from math import cos, pi, sin
from itertools import combinations, permutations
from pathlib import Path
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyBboxPatch

N = 26
def window(visible):
    start = max(visible)
    cycle = [(start + j) % N for j in range(1, N+1)]
    return [c for c in cycle if c not in visible][:12]

def conceal(triple):
    low,mid,high = sorted(triple)
    return high if high-mid <= 12 else low

for triple in combinations(range(N),3):
    hidden = conceal(triple)
    assert hidden in window(set(triple)-{hidden})

suits = '♥♦♣♠'
ranks = ['A','2','3','4','5','6','7','8','9','10','J','Q','K']
def face(c):
    return ranks[c%13]+suits[c//13]

hidden = conceal([1,7,25])
visible = sorted([7,25,27,51])
options = [p for p in permutations(visible) if p[0]<26]
offset = window({7,25}).index(hidden)
table = options[offset]
assert [face(c) for c in table] == ['8♥','K♦','K♠','2♣']
assert offset == 1 and face(hidden)=='2♥'

fig=Figure(figsize=(12.4,33.2),facecolor='white')
ax=fig.add_axes([0,0,1,1],xlim=(0,1240),ylim=(3320,0)); ax.axis('off')
ink='#172e3a'; muted='#4b6067'; red='#a63b40'; blush='#fae9e7'
green='#006b59'; mint='#e0f1e9'; line='#c9d7d3'; navy='#203e48'
def txt(x,y,s,sz=22,col=ink,bold=False,align='left',font='DejaVu Sans'):
    ax.text(x,y,s,ha=align,va='center',fontsize=sz*.72,color=col,
            weight='bold' if bold else 'semibold',family=font)
def box(x,y,w,h,fc,ec='none',r=4):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',fc=fc,ec=ec,lw=1.15))
def rule(y):
    ax.plot([56,1184],[y,y],lw=1,color=line)
def card(x,y,c,w=94,h=112):
    if c is None:
        box(x,y,w,h,navy,navy,7)
        box(x+6,y+6,w-12,h-12,navy,'#9bb4b5',5)
        txt(x+w/2,y+h/2,'?',40,'white',True,'center')
    else:
        tint=red if c<26 else ink
        box(x,y,w,h,'white','#9bafad',7)
        txt(x+10,y+21,ranks[c%13],21,tint,True)
        txt(x+w*.56,y+h*.60,suits[c//13],39,tint,align='center')
def strip(x,y,colors):
    for i,c in enumerate(colors):
        box(x+i*37,y,30,35,blush if c=='R' else '#e4eaec')
        txt(x+i*37+15,y+18,c,17,red if c=='R' else ink,True,'center')

def chip(x,y,c,w=69,h=46,selected=False):
    color=red if c<26 else ink
    box(x,y,w,h,'white',green if selected else '#becac8',5)
    txt(x+w/2,y+h/2,face(c),24,color,True,'center')

txt(56,68,'Four Face-Up Cards: Name the Fifth',54,bold=True,font='DejaVu Serif')
txt(56,140,'Which card is in the pocket?',32,green,True)
for i,c in enumerate(table):
    x=59+i*119; card(x,186,c);txt(x+47,326,f'Slot {i+1}',20,muted,align='center')
card(580,186,None); txt(627,326,'Pocket',20,muted,align='center')
txt(755,204,'The Deal',24,bold=True)
txt(755,247,'Draw five cards. Pocket one from',22)
txt(755,278,'the majority color. Arrange the rest.',22)
rule(366)
txt(56,418,'The Order Is the Message',36,bold=True)
txt(56,468,'Agree on a code: a different arrangement for each possible pocket card.',25)
txt(56,527,'Same Four Cards',21,muted,True)
txt(694,527,'What the Accomplice Reads',21,muted,True)
for j in range(2):
    y=554+j*66
    for k,c in enumerate(options[j]):
        chip(56+k*96,y,c,78,45,k>=2)
    txt(525,y+22,'→',32,green,True)
    txt(694,y+22,['First possible pocket card','Second possible pocket card'][j],25,green,True)
txt(56,716,'Choices per Slot',22,muted)
txt(271,716,'4  ×  3  ×  2  ×  1',27,bold=True)
txt(559,716,'=    24 different messages',27,green,True)
rule(766)

txt(56,820,'Color Narrows the List',36,bold=True)
box(886,799,136,40,blush);txt(954,819,'R = Red',22,red,True,'center')
box(1033,799,151,40,'#e4eaec');txt(1108,819,'B = Black',22,ink,True,'center')
txt(56,897,'Three or Four Alike',28,bold=True)
txt(654,897,'Two of Each Color',28,bold=True)
ax.plot([604,604],[879,1145],color=line,lw=1)
strip(56,934,'RRRB'); strip(319,934,'RRRR')
txt((56+3*37+30+319)/2,951,'or',20,muted,align='center')
for x,count in [(56,23),(319,22)]:
    txt(x+70,1004,str(count),32,green,True,'center')
    txt(x+70,1042,'possible reds',21,align='center')
txt(56,1103,'Majority Color → Pocket Color',24,bold=True)
txt(56,1142,'24 messages cover all 23 or 22 possibilities.',21)
strip(654,934,'RRBB');box(654,934,30,35,'none',red)
txt(822,952,'Red Lead → Red Pocket Card',22,red,True)
txt(654,1008,'Choose 1 of 2 red cards to lead.',22)
txt(654,1045,'Arrange the last 3 in 1 of 6 orders.',22)
txt(654,1103,'2 × 6 = 12 Messages',24,green,True)
box(56,1170,517,64,'#e9eeed')
txt(314,1202,'✓  Every Candidate Has an Order',23,ink,True,'center')
box(654,1170,530,64,mint)
txt(919,1202,'↓  Build the List of 12 Candidates',23,green,True,'center')
ax.plot([920,920],[1234,1272],color=green,lw=2)
box(56,1272,1128,68,navy)
txt(82,1306,'Two of Each Color',30,'white',True)
txt(460,1306,'Send With Five Cards · Decode With Four',24,'white',True)
box(56,1374,164,42,navy);txt(138,1395,'PLAYER',21,'white',True,'center')
txt(244,1395,'Choose the Pocket Card',32,bold=True)
txt(56,1458,'Your Five Cards',22,ink,True)
hand=sorted([*visible,hidden])
for i,c in enumerate(hand):
    x=292+i*89
    chip(x,1434,c)
    if c<26:
        txt(x+34,1497,('Low','Middle','High')[i],17,muted,True,'center')
txt(56,1530,'Keep two of the majority color (here, red).',23)
txt(56,1564,'After the higher of the two, any of the next 12 unseen reds can go in your pocket.',23)
txt(277,1614,'Hearts Rank Below Diamonds',21,red,True,'center')
cx,cy=277,1857
def polar(v,r):
    theta=2*pi*v/N-pi/2
    return (cx+r*cos(theta),cy+r*sin(theta))
blue='#315b78'
ax.add_patch(Circle((cx,cy),177,fill=False,ec=muted,lw=1.6))
for angle in (4,12,20):
    ax.annotate('',xy=polar(angle+.14,177),xytext=polar(angle-.14,177),
                arrowprops=dict(arrowstyle='-|>',color=muted,lw=1.7,mutation_scale=16))
for i in range(N):
    x,y=polar(i,206)
    if i in (1,7,25):
        box(x-25,y-17,50,34,mint if i==1 else blush,green if i==1 else red)
    txt(x,y,face(i),21,red,i in (1,7,25),'center')
txt(cx,cy,'26 Red Cards',23,ink,True,'center')
txt(555,1592,'Try Each Red in the Pocket',25,bold=True)
txt(555,1652,'Pocket',20,ink,True);txt(678,1652,'Count After',20,ink,True)
txt(870,1652,'Position Among Unseen Reds',20,ink,True)
reds=set(hand[:3])
for i,c in enumerate([25,7,1]):
    remaining=reds-{c}
    ordered=[(max(remaining)+j)%26 for j in range(1,27)]
    pos=1+[k for k in ordered if k not in remaining].index(c)
    assert pos==[18,7,2][i]
    y=1681+i*94
    if c==hidden: box(542,y-10,647,74,mint)
    chip(555,y,c);chip(702,y,max(remaining))
    txt(878,y+22,{18:'18th',7:'7th',2:'2nd'}[pos],26,blue if pos>12 else green,True)
    txt(962,y+22,{18:'Out of reach',7:'Also works',2:'Chosen'}[pos],21,ink,True)
txt(555,2014,'Suit order',21,ink,True)
txt(701,2014,'♥ before ♦',23,red,True)
txt(927,2014,'♣ before ♠',23,ink,True)
rule(2135)
box(56,2170,215,42,green);txt(163,2191,'ACCOMPLICE',21,'white',True,'center')
txt(296,2191,'Name the Pocket Card',32,bold=True)
txt(56,2265,'Your Four Slots',22,bold=True)
for i,c in enumerate(table):
    chip(281+i*97,2240,c)
txt(721,2264,'Red Lead: Look for a Red Card',23,red,True)
txt(56,2340,'Count After the Higher Visible Red',23,bold=True)
chip(552,2317,7); txt(648,2341,'lower',20)
chip(803,2317,25,selected=True); txt(898,2341,'higher · count after this',20,green,True)
txt(56,2419,'12 Red-Lead Orders → 12 Unseen Reds',23,bold=True)
txt(656,2419,'Skip',21,ink);chip(722,2396,7);txt(818,2419,'already on the table',21)
candidates=window({7,25})
for i,c in enumerate(candidates):
    x=56+i*94
    chip(x,2460,c,78,47,i==offset)
    txt(x+39,2528,str(i+1),20,green if i==offset else ink,i==offset,'center')
box(56,2574,1128,72,mint)
txt(77,2609,'Second Table Order',24,green,True)
txt(379,2609,'→',28,green,True)
txt(477,2609,'Second Unseen Red',24,green,True)
txt(798,2609,'→',28,green,True)
chip(894,2586,hidden,88,48,True);txt(1007,2610,'in the pocket',21,ink,True)

box(56,2696,1128,570,'#f0f5f4')
txt(84,2748,'Why Is There Always a Card You Can Pocket?',29,navy,True)
txt(84,2801,'Follow the three reds clockwise from the middle card.',23)
# Unroll exactly one revolution. Repeat only the starting card to show closure.
low,middle,high=sorted(reds)
stops=[0,(high-middle)%N,(low-middle)%N,N]
assert stops==[0,18,20,26]
x0,pitch=106,39
y=2936
for pos in range(N+1):
    x=x0+pos*pitch
    ax.plot([x,x],[y-4,y+4],color=muted,lw=1)
ax.plot([x0,x0+N*pitch],[y,y],color=muted,lw=1)
for pos,role_name in zip(stops,['Middle','High','Low','Middle']):
    x=x0+pos*pitch
    txt(x,y-82,role_name,19,ink,True,'center')
    chip(x-33,y-59,(middle+pos)%N,66,40)
    ax.plot([x,x],[y-16,y-6],color=ink,lw=1)
for a,b in zip(stops,stops[1:]):
    x1,x2=x0+pitch*a,x0+pitch*b
    ax.plot([x1+2,x1+2,x2-2,x2-2],[y+9,y+21,y+21,y+9],lw=1.3,color=navy)
    txt((x1+x2)/2,y+46,f'{b-a} steps',19,ink,True,'center')
txt(84,3050,'One of the First Two Gaps Must Be Short',25,green,True)
txt(84,3092,'The last gap takes at least one step. That leaves at most 25 steps for the first two.',21)
txt(84,3127,'If both took 13 steps, they would already fill the whole 26-card circle.',21)
txt(84,3181,'Short first gap',21,ink,True)
txt(355,3181,'Pocket High. Count from Middle, the higher card left.',21)
txt(84,3226,'Short second gap',21,ink,True)
txt(355,3226,'Pocket Low. Count from High, the higher card left.',21)
fig.savefig(Path(__file__).with_name('four-card-code.png'),dpi=160)
