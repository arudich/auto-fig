"""A standalone worked reference for the same-suit parity code."""
from itertools import combinations, permutations
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

RANKS = 'A 2 3 4 5 6 7 8 9 10 J Q K'.split()
SUITS = '♣♦♥♠'
ORDERS = list(permutations((1, 2, 3)))


def candidates(anchor):
    return [r for r in range(1, 14)
            if (r > anchor and (r-anchor)%2 == 0)
            or (r < anchor and (r-anchor)%2 == 1)]


def choose(a,b):
    lo,hi = sorted((a,b))
    return (lo,hi) if (lo+hi)%2 == 0 else (hi,lo)


for r in range(1,14):
    assert len(candidates(r)) == 6
    around = [(r-1+i)%13+1 for i in range(1,13)]
    assert sorted(around[1::2]) == candidates(r)
for a,b in combinations(range(1,14),2):
    start,secret = choose(a,b)
    assert secret in candidates(start)

anchor,hidden = choose(6,10)
choices = candidates(anchor)
index = choices.index(hidden)
others = sorted([(13,'♦'),(4,'♣'),(13,'♠')],key=lambda c:(c[0],SUITS.index(c[1])),reverse=True)
slots = [(anchor,'♥')]+[others[k-1] for k in ORDERS[index]]
assert slots == [(6,'♥'),(4,'♣'),(13,'♠'),(13,'♦')]
assert choices[ORDERS.index(tuple(others.index(c)+1 for c in slots[1:]))] == hidden

W,H=1240,2152
fig=Figure(figsize=(W/100,H/100),facecolor='white')
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0)); ax.axis('off')
ink='#192f3a'; muted='#415963'; red='#a13340'; teal='#006657'
mint='#e0f2ec'; pale='#f1f5f5'; stroke='#c5d1d2'; orange='#994515'
cream='#fff0df'

def text(x,y,s,size=22,color=ink,bold=False,align='left',family='DejaVu Sans'):
    ax.text(x,y,s,fontsize=size*.72,color=color,va='center',ha=align,
            weight='bold' if bold else 'semibold',family=family)

def box(x,y,w,h,fill,edge='none',radius=5):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={radius}',
                               facecolor=fill,edgecolor=edge,linewidth=1.25))

def card(x,y,c,w=82,h=54,focus=False):
    r,s=c
    box(x,y,w,h,'white',teal if focus else stroke)
    text(x+w/2,y+h/2,RANKS[r-1]+s,26,red if s in '♦♥' else ink,True,'center')

def rule(y):
    ax.plot([56,1184],[y,y],color=stroke,lw=1)

def role(y,name,title,color):
    box(56,y,210,45,color)
    text(161,y+23,name,21,'white',True,'center')
    text(296,y+22,title,33,ink,True)

text(56,68,'Four Face-Up Cards: The Parity Code',52,ink,True,family='DejaVu Serif')
text(56,145,'Which Heart Is in the Pocket?',30,teal,True)
for i,c in enumerate(slots):
    x=56+i*156
    card(x,184,c,130,94)
    text(x+65,308,f'Slot {i+1}',21,muted,True,'center')
text(716,231,'→',35,teal,True)
box(830,184,130,94,ink)
text(895,231,'?',39,'white',True,'center')
text(895,308,'Pocket',21,muted,True,'center')
rule(350)
role(388,'PLAYER','Choose a Same-Suit Pair',ink)
box(56,460,1128,59,mint)
text(82,490,'Five Cards, Four Suits',26,ink,True)
text(535,490,'→',29,teal,True)
text(640,490,'At Least One Suit Repeats',26,teal,True)
for i,c in enumerate([(6,'♥'),(10,'♥'),(13,'♦'),(4,'♣'),(13,'♠')]):
    card(106+i*221,554,c,143,64,i<2)
ax.plot([111,111,465,465],[625,636,636,625],color=teal,lw=1.6)
text(288,661,'Pair the hearts',21,teal,True,'center')

text(56,713,'Add the Two Ranks',26,ink,True)
box(56,752,551,88,mint)
text(81,780,'Even Sum',20,teal,True)
text(81,815,'Pocket the higher. Show the lower in slot 1.',21,ink,True)
box(628,752,556,88,pale)
text(653,780,'Odd Sum',20,ink,True)
text(653,815,'Pocket the lower. Show the higher in slot 1.',21,ink,True)

text(56,888,'This Hand',22,muted,True)
text(234,888,'6 + 10 = 16',27,ink,True)
text(437,888,'→',27,teal,True)
text(505,888,'Pocket',21,ink,True)
card(603,860,(hidden,'♥'),102,53,True)
text(815,888,'Show in slot 1',21,ink,True)
card(1027,860,slots[0],102,53)
rule(948)

text(56,997,'Which Cards Could Be in the Pocket?',32,ink,True)
card(56,1038,slots[0],88,55,True)
text(166,1066,'in slot 1',23,ink,True)
text(286,1066,'→',28,teal,True)
text(348,1066,'Only the 12 other hearts can be in the pocket.',25,ink,True)

# Each candidate keeps its horizontal position through the filter.
for x,title,condition in [(56,'Lower Than 6♥','A lower card goes in the pocket only for an odd sum.'),
                          (540,'Higher Than 6♥','A higher card goes in the pocket only for an even sum.')]:
    text(x,1140,title,25,teal,True)
    # Split the condition into the same two short lines on both sides.
    first,second=condition.split(' only ')
    text(x,1178,first,21)
    text(x,1208,'only '+second,21)
for i,r in enumerate(r for r in range(1,14) if r!=anchor):
    x=(56+i*92) if r<anchor else (540+(r-anchor-1)*92)
    eligible=r in choices
    box(x,1244,82,65,mint if eligible else pale,teal if eligible else 'none')
    text(x+41,1277,RANKS[r-1]+'♥',24,red if eligible else muted,True,'center')
    if eligible:
        n=choices.index(r)+1
        text(x+41,1339,f'No. {n}',19,teal,True,'center')
text(56,1382,'Six possible pocket cards, numbered from lowest to highest.',23,ink,True)
rule(1420)
text(56,1460,'Encode the Candidate With the Last Three Slots',29,ink,True)
text(56,1530,'Rank the Other Three',24,ink,True)
for i,c in enumerate(others):
    x=415+i*192
    card(x,1501,c,105,56)
    text(x+53,1585,['1 · Highest','2 · Middle','3 · Lowest'][i],20,teal,True,'center')
text(56,1641,'Break rank ties by suit',21)
for i,s in enumerate('♠♥♦♣'):
    x=378+i*94
    text(x,1641,s,27,red if s in '♦♥' else ink,True)
    if i<3: text(x+48,1641,'>',22,muted)
text(810,1641,'K♠ outranks K♦.',22,ink,True)
text(56,1715,'Candidate',21,muted,True);text(56,1761,'Slot order',21,muted,True)
for i,order in enumerate(ORDERS):
    x=324+i*140
    box(x,1690,118,95,cream if i==index else pale,orange if i==index else 'none')
    text(x+59,1716,str(i+1),22,ink,True,'center')
    text(x+59,1759,' '.join(map(str,order)),24,orange if i==index else ink,True,'center')
rule(1827)
role(1866,'ACCOMPLICE','Read the Four Slots',teal)
for i,c in enumerate(slots):
    x=56+i*151
    card(x,1950,c,127,66,True)
    text(x+63,2045,['Same suit','3 · Lowest','1 · Highest','2 · Middle'][i],19,muted,True,'center')
text(680,1981,'3 1 2',30,orange,True);text(793,1981,'→',28,teal,True)
text(852,1981,'Fifth candidate',25,teal,True)
card(836,2027,(hidden,'♥'),230,69,True)
fig.savefig(Path(__file__).with_name('four-card-parity.png'),dpi=160)
