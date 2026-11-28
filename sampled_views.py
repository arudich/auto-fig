"""Paired views of a sampled rate and its signed integral."""
import numpy as np

from curves import sample


def accumulation(ax, panel):
    from figures import INK, LINE, MUTED, number, point, tone, words
    xs,ys=sample(panel['expr'],point(panel['domain']))
    at=number(panel['at'])
    if not xs[0]<=at<=xs[-1]:
        raise ValueError('Accumulation marker must lie in the domain.')
    # Include the exact cutoff in the trapezoidal integral and both plots.
    x=np.unique(np.append(xs,at))
    rate=np.interp(x,xs,ys)
    total=np.concatenate(([0],np.cumsum(np.diff(x)*(rate[:-1]+rate[1:])/2)))
    at_index=np.searchsorted(x,at)
    unit=words(panel['x'],32)
    rate_label=words(panel['rate'],32)
    total_label=words(panel['total'],32)
    ax.axis('off')
    fill,edge=tone('teal')
    for i,(values,label) in enumerate([(rate,rate_label),(total,total_label)]):
        chart=ax.inset_axes([.075+.51*i,.21,.385,.63])
        chart.set_title(label,fontsize=13,weight='bold',color=INK,loc='left',pad=9)
        chart.set_xlabel(unit,fontsize=10,color=MUTED)
        chart.set_xlim(x[0],x[-1])
        chart.plot(x,values,color=edge if i else tone('blue')[1],lw=2.4)
        chart.vlines(at,0,values[at_index],linestyles='--',colors=edge,lw=1.3)
        if i==0:
            chart.fill_between(x[:at_index+1],0,values[:at_index+1],color=fill)
        else:
            chart.scatter(at,values[at_index],color=edge,zorder=3)
        chart.axhline(0,color=LINE,lw=.8,zorder=0)
        chart.spines[['top','right']].set_visible(False)
        chart.tick_params(labelsize=9,colors=MUTED)
    ax.text(.5,.54,'→',ha='center',va='center',fontsize=20,color=MUTED,transform=ax.transAxes)
    ax.text(.5,.015,f'Signed area to {at:g}   =   accumulated value {total[at_index]:.4g}',
            ha='center',va='center',weight='bold',color=edge,fontsize=12,transform=ax.transAxes)
