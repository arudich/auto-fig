"""A radix-two Fourier stage with both outputs derived from the same partials."""
import math

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch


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
    """Link the defining sum, its weights, and the two outputs they produce."""
    from figures import INK, MUTED, tone

    samples = panel.get('samples', [2, 1, 0, 0, 0, 0, 0, 0])
    k = panel.get('k', 1)
    even, _, odd_term, first, second = fft_pair(samples, k)
    n = len(samples)
    other = k + n // 2
    blue, amber = (tone(t)[1] for t in ('blue', 'orange'))
    purple = '#715096'
    ax.set(xlim=(0, 1000), ylim=(912, 0), aspect='equal')
    ax.axis('off')

    def label(x, y, value, size=12, color=INK, align='left', math=False):
        ax.text(x, y, value, ha=align, va='center', fontsize=size, color=color,
                weight='semibold', parse_math=math, math_fontfamily='dejavusans')

    def band(x, y, width, height, color):
        ax.add_patch(FancyBboxPatch((x,y), width,height, boxstyle='round,pad=0,rounding_size=8',
                                   linewidth=0, facecolor=color, zorder=-1))

    # Each formula term sits above its own definition. All frequencies share the same samples.
    label(12, 23, 'Measure How Strongly Each Frequency Appears', 18)
    label(12, 58, f'N = {n} evenly spaced samples. Each frequency bin k tests k cycles across the record.', 12)
    band(10, 82, 558, 136, '#f1f5f7')
    label(76, 137, r'$X[k]$', 26, INK, 'center', True)
    label(146, 137, '=', 23, MUTED, 'center')
    label(212, 131, r'$\sum_{n=0}^{N-1}$', 23, INK, 'center', True)
    label(309, 137, r'$x[n]$', 26, INK, 'center', True)
    label(367, 137, '·', 23, MUTED, 'center')
    label(463, 137, r'$e^{-2\pi i k n/N}$', 25, purple, 'center', True)
    for x, token, desc in ((76,'Bin result','complex value'), (212,'Sum','all samples'),
                           (309,'Sample','at index n'), (463,'Phase weight','a unit arrow')):
        label(x, 184, token, 11.5, purple if x == 463 else INK, 'center')
        label(x, 204, desc, 10.2, MUTED, 'center')

    label(604, 94, 'Strength in Each Bin', 13)
    spectrum = np.abs(np.fft.fft(samples))
    chart = ax.inset_axes([.612, 1-204/912, .35, 90/912])
    indices = np.arange(n)
    chart.bar(indices, spectrum, color=[purple if j in (k, other) else '#bdcbd0' for j in indices], width=.6)
    chart.set_xlim(-.7, n-.3)
    chart.set_ylim(0, max(float(max(spectrum))*1.25, 1e-8))
    for j in (k, other):
        chart.annotate(display(spectrum[j]), (j,spectrum[j]), xytext=(0,3), textcoords='offset points',
                       ha='center', color=purple, fontsize=9, weight='bold')
    chart.set_xticks(indices)
    chart.tick_params(axis='x', length=0, pad=3, labelsize=8.5)
    chart.set_yticks([])
    for edge in ('top','left','right'):
        chart.spines[edge].set_visible(False)
    chart.spines['bottom'].set_color('#a6b5ba')
    label(604, 239, 'Bar height = |X[k]|', 11, MUTED)
    label(966, 239, 'bin k', 10.5, MUTED, 'right')
    label(12, 244, 'Weight each sample by its arrow, then add the arrows tip to tail.', 11.6)

    ax.plot([12, 981], [268, 268], lw=1, color='#cdd9dd')
    label(12, 296, 'Which Terms Can Two Bins Share?', 18)
    label(12, 330, f'Moving from bin {k} to bin {other} adds n half-turns to the weight at index n.', 12)
    label(978, 330, r'$e^{-\pi i n}=(-1)^n$', 16, purple, 'right', True)
    left, right = 172, 983
    pitch = (right-left)/n
    radius = min(18, pitch*.31)
    for j, sample in enumerate(samples):
        x = left+(j+.5)*pitch
        color = blue if j%2 == 0 else amber
        band(x-pitch*.46, 354, pitch*.92, 162, '#eff5fb' if j%2 == 0 else '#fcf3e9')
        label(x, 369, str(j), 11.4, color, 'center')
        label(x, 397, display(sample), 11 if n < 16 else 8.5, INK, 'center')
        for freq, y in ((k,443), (other,492)):
            angle = -2*math.pi*freq*j/n
            # The data axes point down; complex positive imaginary points up.
            tip = (x+radius*math.cos(angle), y-radius*math.sin(angle))
            ax.add_patch(Circle((x,y), radius, ec='#bcc6c9', fc='white', lw=.75))
            ax.plot([x-radius,x+radius],[y,y], color='#d6dedf', lw=.55)
            ax.add_patch(FancyArrowPatch((x,y), tip, arrowstyle='-|>', color=color,
                                         lw=1.7, mutation_scale=9, shrinkA=0, shrinkB=0))
    for y, text in ((369,'Index n'),(397,'Sample x[n]'),(443,f'Weight at bin {k}'),(492,f'Weight at bin {other}')):
        label(12, y, text, 11.5, MUTED)
    label(178, 539, 'Even n  ·  whole turns  →  same arrow', 12, blue)
    label(600, 539, 'Odd n  ·  extra half-turn  →  reversed arrow', 12, amber)

    ax.plot([12,981],[565,565],lw=1,color='#cdd9dd')
    label(12, 593, 'Reuse Two Half-Size Transforms', 18)
    label(12, 632, 'E   Even-index sum', 13, blue)
    label(32, 659, f'{n//2}-point transform of the even samples', 10.8, MUTED)
    label(32, 684, '=  '+display(even), 14, blue)
    label(12, 734, 'T   Odd-index sum', 13, amber)
    label(32, 761, f'{n//2}-point transform of the odd samples', 10.8, MUTED)
    label(32, 786, r'rotated by $e^{-2\pi i k/N}$', 11, MUTED, math=True)
    label(32, 812, '=  '+display(odd_term), 14, amber)

    # Same scale and origin across both sums; the purple chord is what the spectrum measures.
    pts = np.array([0, even, first, second])
    xmin, xmax = min(pts.real), max(pts.real)
    ymin, ymax = min(pts.imag), max(pts.imag)
    cx, cy = (xmin+xmax)/2, (ymin+ymax)/2
    scale = max(xmax-xmin, ymax-ymin) or 1
    for x, freq, sign, value in ((550,k,'+',first),(844,other,'−',second)):
        label(x, 633, f'Bin {freq}     E {sign} T', 14, INK, 'center')
        box = ax.inset_axes([(x-112)/1000,1-800/912,.224,152/912])
        box.set(xlim=(cx-.83*scale,cx+.83*scale), ylim=(cy-.58*scale,cy+.58*scale), aspect='equal')
        box.axis('off')
        # Collinear contributions can retrace the same pixels. Offset the parallel
        # arrows and join equal endpoints so cancellation and addition stay visible.
        parallel = abs((even.conjugate()*odd_term).imag) <= 1e-12*scale**2
        axis = max((even,odd_term), key=abs)
        separation = .10*scale*1j*axis/abs(axis) if parallel and axis else 0
        if separation:
            for base, end in ((0,-separation),(even,even-separation),(value,value+separation)):
                box.plot([base.real,end.real],[base.imag,end.imag], color='#a9b8bd', lw=.8, ls=':')
        for a,b,color,style,offset in ((0,even,blue,'-',-separation),(even,value,amber,'-',0),
                                      (0,value,purple,'--',separation)):
            if abs(b-a) > scale*1e-12:
                a, b = a+offset, b+offset
                box.add_patch(FancyArrowPatch((a.real,a.imag),(b.real,b.imag),arrowstyle='-|>',
                              color=color,linestyle=style,lw=1.9,mutation_scale=12,
                              connectionstyle='arc3,rad=0',shrinkA=0,shrinkB=0))
        box.scatter([0],[0], s=18, color=INK, zorder=5)
        label(x, 822, f'X[{freq}] = '+display(value), 12, INK, 'center')
        label(x, 847, f'Arrow length  {display(abs(value))}', 11.5, purple, 'center')

    band(10, 871, 973, 41, '#eaf1f3')
    label(24, 892, 'Repeat at Every Split', 13)
    label(270, 892, r'All $N$ bins: direct sums  $O(N^2)$     →     radix-2 FFT  $O(N\,\log_2 N)$', 13, math=True)
