"""Compare two binary decision thresholds against the same labeled measurements."""
from matplotlib.patches import Rectangle


def threshold_data(panel):
    from figures import items, number, words
    classes=items(panel['classes'],2,2)
    labels=[words(c['label'],18) for c in classes]
    if len(set(labels))!=2:
        raise ValueError('Use two distinct class names.')
    samples=sorted((number(x),i) for i,c in enumerate(classes) for x in items(c['values'],10))
    xs=sorted({x for x,_ in samples})
    if len(xs)<2:
        raise ValueError('A threshold comparison needs two distinct reading values.')
    def errors(cut):
        return [(x,i) for x,i in samples if (x>=cut)!=i]
    if 'cutoffs' in panel:
        cuts=[number(x) for x in items(panel['cutoffs'],2,2)]
    else:
        gaps=[(a+b)/2 for a,b in zip(xs,xs[1:])]
        # Include the two constant predictions, which can be the nearest worse split.
        gaps=[xs[0]-(xs[1]-xs[0])/2,*gaps,xs[-1]+(xs[-1]-xs[-2])/2]
        best=min(gaps,key=lambda c:(len(errors(c)),abs(c-(xs[0]+xs[-1])/2)))
        alternatives=[c for c in gaps if len(errors(c))>len(errors(best))]
        other=min(alternatives or [c for c in gaps if c!=best],key=lambda c:abs(c-best))
        cuts=[best,other]
    return labels,samples,cuts,[errors(c) for c in cuts]


def threshold_headline(panel):
    _,samples,(a,b),_=threshold_data(panel)
    changed=sum((x>=a)!=(x>=b) for x,_ in samples)
    return 'Decision Stump · '+{0:'Both Cutoffs Give the Same Predictions',
                               1:'One Reading Changes Sides'}.get(changed,f'{changed} Readings Change Sides')


def threshold(ax,panel):
    from figures import INK,MUTED,LINE,tone
    labels,samples,cuts,mistakes=threshold_data(panel)
    ax.axis('off')
    styles=[(tone('blue'),'o'),(tone('purple'),'^')]
    ax.text(.02,.95,'Observed class',transform=ax.transAxes,fontsize=11,color=MUTED,weight='bold')
    for i,label in enumerate(labels):
        x=.22+.31*i
        (face,edge),marker=styles[i]
        ax.plot(x,.96,marker=marker,ms=10,mfc=face,mec=edge,transform=ax.transAxes)
        ax.text(x+.02,.95,label,transform=ax.transAxes,fontsize=12,color=edge,weight='bold')
    start=min(min(cuts),samples[0][0])
    end=max(max(cuts),samples[-1][0])
    pad=(end-start)*.09
    lo,hi=start-pad,end+pad
    # Stack nearby readings in fixed lanes in both views, preserving their true x coordinates.
    last=[]
    lanes=[]
    for x,_ in samples:
        lane=next((j for j,t in enumerate(last) if (x-t)/(hi-lo)>.06),len(last))
        if lane==len(last):
            last.append(x)
        else:
            last[lane]=x
        lanes.append(lane)
    for i,(cut,wrong) in enumerate(zip(cuts,mistakes)):
        row=ax.inset_axes([.025,.51-.47*i,.95,.38])
        row.set(xlim=(lo,hi),ylim=(-.6,len(last)+.98))
        row.axis('off')
        top=len(last)-.17
        row.text(0,1.00,f'Predict {labels[0]} below {cut:g} · {labels[1]} at or above',transform=row.transAxes,
                 fontsize=12,color=INK,weight='bold',va='bottom')
        row.text(1,1.00,f'{len(wrong)} '+('error' if len(wrong)==1 else 'errors'),transform=row.transAxes,
                 fontsize=13,color=tone('red')[1] if wrong else INK,weight='bold',ha='right',va='bottom')
        for a,b,((face,_),_) in zip((lo,cut),(cut,hi),styles):
            row.add_patch(Rectangle((a,-.17),b-a,top+.17,facecolor=face,edgecolor='none',alpha=.53))
        row.plot([cut,cut],[-.17,top+.12],color=INK,lw=1.4,ls='--')
        row.text(cut,top+.16,f'{cut:g}',ha='center',va='bottom',color=INK,weight='bold',fontsize=10)
        prev=None
        for (x,actual),lane in zip(samples,lanes):
            (face,edge),marker=styles[actual]
            row.plot(x,lane+.27,marker=marker,ms=11,mec=edge,mfc=face,mew=1.6)
            if (x>=cut)!=actual:
                row.plot(x,lane+.27,marker='o',ms=19,mec=tone('red')[1],mfc='none',mew=2.1)
            if prev is None or (x-prev)/(hi-lo)>.06:
                row.text(x,-.25,f'{x:g}',ha='center',va='top',color=MUTED,fontsize=10,weight='bold')
                prev=x
        if len(wrong)==1:
            x,actual=wrong[0]
            row.text(.5,-.15,f'Reading {x:g}   ·   observed {labels[actual]}   →   predicted {labels[int(x>=cut)]}',
                     transform=row.transAxes,ha='center',fontsize=11,color=tone('red')[1],weight='bold')
