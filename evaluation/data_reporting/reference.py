"""Local grading references for datasets whose computations we control."""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

INK = '#162c3d'
MUTED = '#435c6b'
COLORS = ('#196490', '#aa531d', '#08746a')


def page(title, subtitle, figsize):
    figure = Figure(figsize=figsize, facecolor='white')
    figure.text(.052, .951, title, fontsize=26, weight='bold', va='top', color=INK)
    figure.text(.052, .884, subtitle, fontsize=13, va='top', color=MUTED)
    return figure


def centers(ax, data, at):
    points = np.array(data['points'])
    state = data['states'][at]
    xyz = np.array(state['centers'])
    for i, color in enumerate(COLORS):
        cloud = points[np.array(state['labels']) == i]
        ax.scatter(*cloud.T, color=color, alpha=.66, s=24, linewidth=0, depthshade=False)
        path = np.array([step['centers'][i] for step in data['states'][:at+1]])
        if at:
            ax.plot(*path.T, color=color, linewidth=2.2, alpha=.9)
        ax.scatter(*xyz[i], color=color, s=100, marker='X', edgecolors='white',
                   linewidth=1.3, depthshade=False, zorder=12)
    ax.set(xlim=(-5, 5), ylim=(-4, 6), zlim=(-4, 5), xlabel='X', ylabel='Y', zlabel='Z')
    ax.view_init(elev=21, azim=-62)
    ax.set_box_aspect((10, 10, 9))
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_major_locator(MaxNLocator(4, integer=True))
    ax.tick_params(labelsize=9, pad=0)


def trajectory(data):
    states = data['states']
    final = len(states)-1
    fig = page('How K-Means Centers Find Three Clusters',
               'Same 66 points and camera angle · X marks a center · Lines trace center movement', (14, 9))
    positions = fig.add_gridspec(2, 3, left=.053, right=.96, top=.77, bottom=.102,
                                 hspace=.36, height_ratios=(2.3, 1))
    for i, (at, title) in enumerate([(0, 'All Centers Start in One Cloud'),
                                     (2, 'Centers Move as Assignments Change'),
                                     (final, 'Assignments Stabilize')]):
        ax = fig.add_subplot(positions[0, i], projection='3d')
        centers(ax, data, at)
        ax.set_title(f'Iteration {at}\n{title}', fontsize=12, weight='bold', pad=13, color=INK)
    ax = fig.add_subplot(positions[1, :])
    values = [step['inertia'] for step in states]
    ax.plot(range(len(values)), values, marker='o', markersize=7, color=COLORS[0], linewidth=2.6)
    ax.set_title('Within-Cluster Sum of Squared Distances (Log Scale)', loc='left',
                 fontsize=12, weight='bold', color=INK, pad=12)
    ax.set(yscale='log', xlabel='Completed Center Updates',
           xticks=range(len(values)), xlim=(-.12, final+.4))
    ax.set_yticks([100, 300, 1000, 2000], labels=['100','300','1,000','2,000'])
    ax.grid(axis='y', alpha=.22)
    for i, value in enumerate(values):
        ax.annotate(f'{value:,.0f}', (i, value), xytext=(0, 9), textcoords='offset points',
                    ha='center', weight='bold', color=INK, fontsize=11)
    ax.set_ylim(51, max(values)*1.45)
    ax.spines[['top', 'right']].set_visible(False)
    return fig


def chirps(data):
    fig = page('Two Frequency Sweeps Cross in One Signal',
               'The waveform combines both sweeps. The spectrogram separates them by frequency.', (13, 8))
    grids = fig.add_gridspec(2, 1, left=.11, right=.86, top=.81, bottom=.12,
                            hspace=.16, height_ratios=(1, 2.6))
    wave = fig.add_subplot(grids[0])
    heat = fig.add_subplot(grids[1], sharex=wave)
    time = np.arange(len(data['samples'])) / data['sampleRateHz']
    wave.plot(time, data['samples'], linewidth=.9, color=COLORS[0])
    wave.set(ylabel='Amplitude', ylim=(-2, 2))
    wave.set_yticks([-2, 0, 2])
    wave.tick_params(labelbottom=False)
    power = np.array(data['powerDeciDb']) / 10
    image = heat.pcolormesh(data['seconds'], data['frequencyHz'], power, shading='nearest',
                           cmap='magma', vmin=-55, vmax=-10)
    heat.set(xlabel='Time (s)', ylabel='Frequency (Hz)', xlim=(0,time[-1]+1/data['sampleRateHz']), ylim=(0,80))
    heat.yaxis.set_major_locator(MaxNLocator(5))
    cross = (59-13)/(8+9)
    for ax in (wave, heat):
        ax.axvline(cross, linestyle='--', color='#758a99' if ax is wave else 'white', alpha=.86,
                   linewidth=1)
        ax.spines[['top', 'right']].set_visible(False)
    wave.annotate('Sweeps cross near 2.7 s', (cross, 2), xytext=(8, 2), textcoords='offset points',
                  color=INK, fontsize=11, weight='bold')
    bar_ax = fig.add_axes([.89,.17,.015,.39])
    fig.colorbar(image, cax=bar_ax, label='Power Density (dB/Hz)')
    return fig


def draw_reference(name, data, path):
    from .second_references import ARTISTS

    artist = {'kmeans-3d-trajectory': trajectory, 'crossing-chirps': chirps, **ARTISTS}[name]
    artist(data).savefig(path, dpi=145)
