"""Expand a selected subset while retaining the scale of its source population."""
from matplotlib.patches import Polygon, Rectangle


def cohort(ax, panel):
    from figures import INK, LINE, MUTED, items, tone, words
    groups=items(panel['groups'],4,2)
    population=words(panel['population'],36)
    selection=words(panel['selection'],36)
    counts=[]
    palette=('blue','teal','purple','orange')
    for i,group in enumerate(groups):
        total,selected=group['total'],group['selected']
        if type(total) is not int or type(selected) is not int or not 0<=selected<=total<=100_000_000:
            raise ValueError('Supply integer counts with selected between zero and total.')
        counts.append((words(group['label'],24),total,selected,tone(group.get('tone',palette[i]))[1]))
    n=sum(total for _,total,_,_ in counts)
    k=sum(selected for _,_,selected,_ in counts)
    if n==0:
        raise ValueError('The source population must contain at least one item.')

    height=3.4+1.15*((len(counts)+1)//2)
    ax.set(xlim=(0,1),ylim=(0,height))
    ax.axis('off')
    left,width=.03,.94
    selected_width=width*k/n
    source_y,detail_y=height-.65,height-1.95
    ax.text(left,height-.29,f'{population}   {n:,}',weight='bold',color=INK,fontsize=15)
    ax.barh(source_y,width,left=left,height=.34,color=LINE)
    if k:
        ax.add_patch(Polygon([(left,source_y-.17),(left+selected_width,source_y-.17),
                              (left+width,detail_y+.19),(left,detail_y+.19)],
                             closed=True,facecolor='#eff4f6',edgecolor=LINE,lw=.9))
    ax.text(left+.012,height-1.38,f'{selection}   {k:,} of {n:,}  ({100*k/n:.3g}%)',
            fontsize=12,color=INK,weight='bold',bbox=dict(facecolor='white',edgecolor='none',pad=2))
    start=0
    for _,_,selected,color in counts:
        if selected:
            for y,h,denominator in ((source_y,.34,n),(detail_y,.38,k)):
                ax.add_patch(Rectangle((left+width*start/denominator,y-h/2),
                                       width*selected/denominator,h,facecolor=color))
        start+=selected
    if not k:
        ax.text(left,detail_y,'Empty selection',color=MUTED,fontsize=12)
    # Equal-length tracks let readers compare proportions across different denominators.
    for i,(label,total,selected,color) in enumerate(counts):
        x=left+.49*(i%2)
        y=height-2.62-1.15*(i//2)
        ax.text(x,y+.09,label,va='center',fontsize=13,weight='bold',color=color)
        rate=f'{selected:,} of {total:,} selected ({100*selected/total:.3g}%)' if total else 'No items in this group'
        ax.text(x,y-.14,rate,va='center',fontsize=10,color=INK)
        for j,(scope,count,denominator) in enumerate([('All',total,n),('Selected',selected,k)]):
            row=y-.47-.33*j
            begin=x+.09
            ax.text(x,row,scope,va='center',fontsize=10,color=MUTED)
            ax.plot([begin,begin+.115],[row,row],lw=5,color=LINE,solid_capstyle='butt')
            if denominator:
                fraction=count/denominator
                ax.plot([begin,begin+.115*fraction],[row,row],lw=5,color=color,solid_capstyle='butt')
                value=f'{count:,} of {denominator:,}  ·  {100*fraction:.3g}%'
            else:
                value='0 items'
            ax.text(begin+.126,row,value,va='center',fontsize=10,weight='bold',color=INK)
