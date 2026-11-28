"""A radix-two Fourier stage with both outputs derived from the same partials."""
import math

import numpy as np
from matplotlib.patches import FancyBboxPatch


def fft_pair(samples, k):
    from figures import items, number
    values = np.array([number(v) for v in items(samples, 16, 4)])
    n = len(values)
    if n not in (4, 8, 16) or type(k) is not int or not 0 <= k < n // 2:
        raise ValueError('Use 4, 8 or 16 real samples and an integer bin from 0 through N/2 − 1.')
    even, odd = (np.fft.fft(values[offset::2])[k] for offset in (0, 1))
    rotated = odd * np.exp(-2j * math.pi * k / n)
    return even, odd, rotated, even + rotated, even - rotated


def display(z):
    def component(x):
        return f'{float(x):.3g}'.replace('-', '−')
    r, i = (0 if abs(x) < 1e-10 else x for x in (z.real, z.imag))
    if not i:
        return component(r)
    magnitude = '' if abs(i) == 1 else component(abs(i))
    sign = (' − ' if i < 0 else ' + ') if r else ('−' if i < 0 else '')
    return (component(r) if r else '') + sign + magnitude + 'i'


def butterfly(ax, panel):
    from figures import INK, MUTED, tone
    # A unit shift between two sparse impulses exposes the complex phase.
    samples = panel.get('samples', [2, 1, 0, 0, 0, 0, 0, 0])
    k = panel.get('k', 1)
    even, odd, rotated, upper, lower = fft_pair(samples, k)
    n = len(samples)
    blue, orange, neutral = (tone(t) for t in ('blue', 'orange', 'neutral'))
    ax.set(xlim=(0, 1), ylim=(-.32, 1))
    ax.axis('off')

    def label(x, y, value, size=11, color=INK, align='left', **kw):
        ax.text(x, y, value, ha=align, va='center', fontsize=size,
                color=color, weight='semibold', **kw)

    def wire(xs, ys, color):
        # The white underlay visibly separates wires at a crossing.
        ax.plot(xs, ys, color='white', lw=6, solid_capstyle='round')
        ax.plot(xs, ys, color=color, lw=2.2, solid_capstyle='round')

    label(.025, .95, 'Split the FFT Input by Index', 15)
    label(.975, .95, f'{n} samples   /   paired bins {k} and {k+n//2}', 11, MUTED, 'right')
    for parity, (y, paint, name) in enumerate(((.79, blue, 'Even'), (.62, orange, 'Odd'))):
        label(.025, y, name, 13, paint[1])
        for j in range(n//2):
            index = 2*j + parity
            x = .165 + j * (.56 / (n//2))
            label(x, y+.038, f'x[{index}]', 9, MUTED, 'center')
            label(x, y-.028, display(samples[index]), 12, paint[1], 'center')
        label(.725, y+.035, f'{n//2}-point transform · bin {k}', 9.5, MUTED)
        label(.725, y-.033, f'{"E" if parity == 0 else "O"} = {display(odd if parity else even)}', 13, paint[1])

    ax.axhline(.51, xmin=.025, xmax=.975, color='#ced8db', lw=1)
    label(.025, .445, 'Combine the Same Two Contributions Twice', 15)
    top, bottom = .30, .115
    label(.025, top, f'E = {display(even)}', 13, blue[1])
    label(.025, bottom+.035, f'Rotate O by {display(-360*k/n)}°', 10, MUTED)
    label(.025, bottom-.029, f'T = {display(rotated)}', 13, orange[1])
    for y, other, paint in ((top, bottom, blue), (bottom, top, orange)):
        wire([.29, .65], [y, y], paint[1])
        port = other + (.038 if other == bottom else -.038)
        wire([.37, .57, .65], [y, port, port], paint[1])
        # Route to distinct input ports on each combine node.
        ax.scatter([.37], [y], s=28, color=paint[1], zorder=5)
    for y, sign, index, value in ((top, '+', k, upper), (bottom, '−', k+n//2, lower)):
        ax.add_patch(FancyBboxPatch((.65, y-.053), .074, .106,
                     boxstyle='round,pad=0.004,rounding_size=.012', fc=neutral[0], ec='none', zorder=5))
        label(.687, y, sign, 18, INK, 'center', zorder=6)
        label(.755, y+.035, f'Bin {index}    E {sign} T', 10.5, MUTED)
        label(.755, y-.033, display(value), 15)

    ax.axhline(.015, xmin=.025, xmax=.975, color='#ced8db', lw=1)
    label(.025, -.065, 'Why the Sign Flips', 15)
    label(.025, -.16, f'Moving from bin {k} to bin {k+n//2} adds half a turn per sample index.', 10.5)
    label(.025, -.245, 'Even index  →  whole turns', 10.5, blue[1])
    label(.405, -.245, 'Odd index  →  extra half turn', 10.5, orange[1])
    # The opposite phasors are the two weights applied to the same odd partial.
    wheel = ax.inset_axes([.79, .014, .18, .205])
    wheel.set(xlim=(-1.35, 1.35), ylim=(-1.35, 1.35), aspect='equal')
    wheel.set_axis_off()
    angles = np.linspace(0, 2*math.pi, 241)
    wheel.plot(np.cos(angles), np.sin(angles), color='#c7d2d8', lw=1.15)
    wheel.axhline(0, color='#d8e0e3', lw=.7)
    wheel.axvline(0, color='#d8e0e3', lw=.7)
    phase = -2*math.pi*k/n
    for sign, style in ((1, '-'), (-1, '--')):
        tip = (sign*math.cos(phase), sign*math.sin(phase))
        wheel.annotate('', xy=tip, xytext=(0, 0), arrowprops=dict(arrowstyle='-|>',
                       color=orange[1], lw=2, linestyle=style, shrinkA=0, shrinkB=0))
