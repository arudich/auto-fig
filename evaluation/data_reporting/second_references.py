"""Grading figures for the second reporting batch."""

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Circle
from matplotlib.ticker import FuncFormatter, PercentFormatter

from .reference import COLORS, INK, MUTED, page


def pyramid(data):
    fig = page('The U.S. Population Pyramid in 2020',
               'April 1 estimates for ages 0–84 · Census Bureau middle series', (11,7.5))
    ax = fig.add_axes([.10,.12,.61,.68])
    age = data['ages']
    male, female = np.array([data['maleThousands'],data['femaleThousands']])/1000
    ax.barh(age,-male,.92,color=COLORS[0],zorder=3)
    ax.barh(age,female,.92,color=COLORS[2],zorder=3)
    ax.axvline(0, color='white', lw=1,zorder=4)
    ax.set(xlim=(-2.7,2.7), ylim=(-.5,87), xlabel='Population (Millions)',
           ylabel='Age (Years)', yticks=range(0,85,10), xticks=range(-2,3))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_: f'{abs(x):g}'))
    ax.set_axisbelow(True)
    ax.grid(axis='x', color='#e1e9ee')
    ax.spines[['top','left','right']].set_visible(False)
    ax.text(-1.34,88,'Male',ha='center',weight='bold',color=COLORS[0],fontsize=14)
    ax.text(1.34,88,'Female',ha='center',weight='bold',color=COLORS[2],fontsize=14)
    for y, heading in [(29,'Age 29 Peaks on Both Sides'),(84,'More Women at Age 84')]:
        ax.hlines(y,-male[y],female[y],lw=1,color='white',zorder=5)
        ax.annotate(heading,(female[y],y),xytext=(2.95,y),textcoords='data',
                    ha='left',va='center',weight='bold',fontsize=11,color=INK,
                    arrowprops={'arrowstyle':'-','color':'#8495a3','shrinkB':4},
                    annotation_clip=False)
    return fig


def survival(data):
    fig = page('Censoring Leaves Estimated Survival at 50%',
               'A 20-unit reliability test · Kaplan–Meier estimate', (11,7))
    ax = fig.add_axes([.1,.19,.83,.59])
    t, estimate, lower, upper, _ = np.array(data['estimates']).T
    ax.fill_between(t,lower,upper,step='post',color='#d6e8f5',label='95% Confidence Interval')
    ax.step(t,estimate,where='post',lw=2.7,color=COLORS[0],label='Estimated Survival')
    ax.plot(t[1:-1],estimate[1:-1],'o',ms=4,color=COLORS[0])
    ax.plot(t[-1],estimate[-1],marker='+',ms=16,mew=2,color=COLORS[1])
    ax.annotate('Last Failure\n386 h · 50% Survival',(386,.5),xytext=(310,.23),
                arrowprops={'arrowstyle':'-','color':MUTED},ha='right',weight='bold',color=INK)
    ax.annotate('10 Units Removed\n500 h · No Further Drop',(500,.5),xytext=(500,.86),
                arrowprops={'arrowstyle':'-','color':COLORS[1]},ha='right',weight='bold',color=COLORS[1])
    ax.set(xlim=(0,535),ylim=(0,1.045),xlabel='Hours on Test',ylabel='Survival Probability')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y', alpha=.24)
    ax.legend(loc='lower left',frameon=False,fontsize=10)
    return fig


def network(data):
    n = len(data['members'])
    xy = np.array(data['layout'])
    groups = np.array(data['members'])
    fig = page('Most Karate Club Ties Were Within the Eventual Factions',
               '34 members · Color marks the faction each member joined', (13.8,7.1))
    ax = fig.add_axes([.07,.12,.58,.68])
    within, across = [], []
    for a,b,_ in data['links']:
        (within if groups[a]==groups[b] else across).append((a,b))
    for edges,color,width,alpha in [(within,'#acbdc9',1,.60),(across,COLORS[1],1.7,.85)]:
        for a,b in edges:
            ax.plot(*xy[[a,b]].T,color=color,linewidth=width,alpha=alpha,zorder=1)
    sizes = np.bincount([i for a,b,_ in data['links'] for i in (a,b)], minlength=n)
    for i,name in enumerate(data['clubs']):
        sel = groups == i
        ax.scatter(*xy[sel].T,s=32+4*sizes[sel],color=(COLORS[0],COLORS[2])[i],
                   edgecolor='white',lw=.7,zorder=2,label=name)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.legend(loc='lower center',bbox_to_anchor=(.5,-.10),ncol=2,frameon=False,fontsize=12)
    right = fig.add_axes([.67,.30,.275,.37])
    right.barh([1,0],[len(within),len(across)],height=.33,color=['#acbdc9',COLORS[1]])
    for y,label,count in [(1,'Within a Faction',len(within)),(0,'Across Factions',len(across))]:
        right.text(0,y+.24,label,color=INK,weight='bold',fontsize=12)
        right.text(count+2,y,str(count),va='center',color=INK,weight='bold',fontsize=14)
    right.set(xlim=(0,76),ylim=(-.35,1.5))
    right.axis('off')
    return fig


def transport(data):
    fig = page('Upwind Smears a Pulse, Lax–Wendroff Makes It Ring',
               f'One starting profile · {data["steps"]} steps · Courant number {data["courant"]}', (13,7))
    grid = fig.add_gridspec(2,2,left=.10,right=.95,bottom=.13,top=.79,
                           hspace=.50,wspace=.23,height_ratios=(.55,1))
    start = fig.add_subplot(grid[0,:])
    x = data['x']
    start.step(x,data['initial'],where='mid',color=MUTED,lw=2)
    start.step(x,data['exact'],where='mid',color=INK,lw=1.8,linestyle='--')
    start.text(.245,.72,'Start',ha='center',color=INK,weight='bold')
    start.text(.495,.72,'Exact',ha='center',color=INK,weight='bold')
    start.annotate('',(.49,.29),xytext=(.25,.29),
                   arrowprops={'arrowstyle':'->','color':MUTED})
    start.set_title('Translate the Same Pulse',loc='left',fontsize=13,weight='bold',color=INK)
    start.tick_params(labelbottom=False)
    for i,(key,title,color) in enumerate([('upwind','Upwind · Blurred Edges',COLORS[0]),
                                         ('laxWendroff','Lax–Wendroff · Overshoot',COLORS[1])]):
        ax = fig.add_subplot(grid[1,i])
        ax.step(x,data['exact'],where='mid',color=INK,lw=1.6,linestyle='--',label='Exact Shift')
        ax.step(x,data[key],where='mid',color=color,lw=2.1,label='Numerical Result')
        ax.set(xlim=(0,1),ylim=(-.3,1.35),xlabel='Position',yticks=[0,.5,1])
        ax.set_title(title,loc='left',fontsize=13,weight='bold',color=color)
        ax.legend(loc='upper right',frameon=False,fontsize=10)
        ax.grid(axis='y', alpha=.22)
    start.set(xlim=(0,1),ylim=(-.1,1.2),yticks=[0,1])
    for ax in fig.axes:
        ax.spines[['top','right']].set_visible(False)
    return fig


def routes(data):
    fig = page('A Swarm Finds a Route Around Two Obstacles',
               'Each particle proposes one route by moving two waypoints', (14,7.6))
    grid = fig.add_gridspec(2,3,left=.065,right=.955,bottom=.14,top=.79,hspace=.42,
                           height_ratios=(1.35,1))
    history = np.array(data['history'])
    target = data['minimumClearance']
    for i,(stage,title) in enumerate(zip(data['snapshots'],['Initial Guesses','First Feasible Route','Final Best Route'])):
        ax = fig.add_subplot(grid[0,i])
        iteration = stage['step']
        color = COLORS[2] if history[iteration,1]>=target else COLORS[1]
        for ox,oy,radius in data['obstacles']:
            ax.add_patch(Circle((ox,oy),radius+target,ec='#96a7b3',ls='--',lw=1,fc='none',zorder=1))
            ax.add_patch(Circle((ox,oy),radius,fc='#d2dbe1',ec='#8c9daa',alpha=.9,zorder=1))
        horizontal = [data['start'][0],*data['waypointX'],data['goal'][0]]
        for middle in stage['candidates']:
            ax.plot(horizontal,[data['start'][1],*middle,data['goal'][1]],color='#8397a5',lw=.8,alpha=.28)
        ax.plot(horizontal,[data['start'][1],*stage['leader'],data['goal'][1]],
                color=color,lw=2.8,marker='o',ms=4,zorder=4)
        ax.set_title(f'{title} · Step {iteration}',color=INK,fontsize=13,weight='bold')
        ax.text(horizontal[0],-.43,'Start',ha='center',fontsize=10,color=INK)
        ax.text(horizontal[-1],-.43,'Goal',ha='center',fontsize=10,color=INK)
        ax.set(xlim=(-4.7,4.7),ylim=(-3.05,3.05),aspect='equal')
        ax.axis('off')
    fig.legend(handles=[Line2D([],[],color='#96a7b3',ls='--',label=f'{target:.2f}-Unit Clearance Boundary'),
                        Line2D([],[],color='#8397a5',lw=1,label='Current Candidate Paths')],
               loc='center',bbox_to_anchor=(.51,.49),ncol=2,frameon=False)
    ax = fig.add_subplot(grid[1,:])
    ax.plot(history[:,1],color=COLORS[0],lw=2.4)
    ax.axhline(target,color=COLORS[2],ls='--',lw=1)
    first = data['snapshots'][1]['step']
    ax.scatter([first],[history[first,1]],color=COLORS[2],s=34,zorder=5)
    ax.annotate(f'First Feasible · Step {first}',(first,history[first,1]),xytext=(first+2,-.35),
                arrowprops={'arrowstyle':'-','color':MUTED},color=INK,weight='bold')
    ax.text(40,target+.06,'Minimum Clearance',ha='right',color=COLORS[2],weight='bold')
    ax.axhline(0,color='#c2cdd5',lw=.8)
    ax.set(xlim=(0,41),ylim=(-1,.54),xlabel='Swarm Update',ylabel='Best Route Clearance')
    ax.spines[['top','right']].set_visible(False)
    return fig


ARTISTS = {
    'census-age-pyramid': pyramid,
    'reliability-with-censoring': survival,
    'karate-club-links': network,
    'advected-square-pulse': transport,
    'swarm-obstacle-routes': routes,
}
