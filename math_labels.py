"""Handle mathematical notation at the boundary where a label becomes visible."""
import re
from functools import lru_cache

from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import get_unicode_index
from matplotlib.path import Path
from matplotlib.textpath import TextPath, TextToPath

# Paths and ordinary identifiers can contain backslashes and underscores too.
RAW_COMMAND = re.compile(r'\\([A-Za-z]+)\b')
WINDOWS_PATH = re.compile(r'(?:[A-Za-z]:\\|\\\\)[^\s]+')
BRACED_SCRIPT = re.compile(r'[_^]\{')
DELIMITERS = re.compile(r'\\\((.*?)\\\)|\\\[(.*?)\\\]|\$\$(.*?)\$\$', re.S)
DOLLAR = re.compile(r'(?<!\\)\$')
MONEY = re.compile(r'\d[\d,]*(?:\.\d+)?(?:\b|$)')
UNBRACED_FONT = re.compile(r'\\(mathbf|mathrm|mathit|mathsf|mathtt|mathcal|mathbb|mathfrak|boldsymbol)(?![A-Za-z])\s*([A-Za-z0-9]|\\[A-Za-z]+)')
BOLD_ALIAS = re.compile(r'\\bm(?![A-Za-z])')
COMPACT_FRACTION = re.compile(r'\\frac\s*([0-9])\s*([0-9])')
RELATION_ALIAS = re.compile(r'\\(le|ge|ne)(?![A-Za-z])')
RELATION_NAMES = {'le': 'leq', 'ge': 'geq', 'ne': 'neq'}
ERROR = 'Use balanced $...$ for a body equation, or write the label in Unicode.'


def _math(fragment):
    fragment = RELATION_ALIAS.sub(lambda m: '\\' + RELATION_NAMES[m[1]], fragment)
    fragment = BOLD_ALIAS.sub(lambda _: r'\boldsymbol', fragment)
    fragment = COMPACT_FRACTION.sub(lambda m: r'\frac{' + m[1] + '}{' + m[2] + '}', fragment)
    return UNBRACED_FONT.sub(lambda m: '\\' + m[1] + '{' + m[2] + '}', fragment)


def _plain(fragment):
    def symbol(match):
        if match.string[match.end():].startswith(("{", "_", "^")):
            raise ValueError(ERROR)
        try:
            return chr(get_unicode_index(match[1]))
        except ValueError:
            raise ValueError(f'Unrendered {match[0]} in a label. {ERROR}') from None
    if BRACED_SCRIPT.search(fragment) or any(mark in fragment for mark in (r'\(', r'\)', r'\[', r'\]')):
        raise ValueError(ERROR)
    # Shield file paths embedded in prose, leaving adjacent notation available.
    pieces = []
    start = 0
    for path in WINDOWS_PATH.finditer(fragment):
        pieces.extend((RAW_COMMAND.sub(symbol, fragment[start:path.start()]), path[0]))
        start = path.end()
    pieces.append(RAW_COMMAND.sub(symbol, fragment[start:]))
    return ''.join(pieces)


@lru_cache(maxsize=2048)
def prepare_label(value):
    """Return display text and whether Matplotlib must typeset part of it."""
    if not any(c in value for c in ('$', '\\', '^{', '_{')):
        return value, False
    value = DELIMITERS.sub(lambda m: '$' + next(part for part in m.groups() if part is not None) + '$', value)
    # A compact bare formula has an unambiguous extent. Typeset it using the
    # same parser as explicitly delimited equations, including syntax errors.
    if ('$' not in value and not re.search(r'\s', value) and not WINDOWS_PATH.search(value)
            and (BRACED_SCRIPT.search(value) or re.search(r'\\[A-Za-z]+\{', value))):
        return '$' + _math(value) + '$', True
    marks = list(DOLLAR.finditer(value))
    if marks and all(MONEY.match(value, m.end()) for m in marks):
        return _plain(value).replace(r'\$', '$'), False
    parts = []
    cursor = 0
    in_math = False
    has_math = False
    for index, mark in enumerate(marks):
        segment = value[cursor:mark.start()]
        parts.append(_math(segment) if in_math else _plain(segment))
        # A currency amount followed by prose can share a label with an equation.
        amount = MONEY.match(value, mark.end())
        if (not in_math and amount and (index + 1 == len(marks) or
                (len(marks) - index) % 2 and value[amount.end():].startswith(' '))):
            parts.append(r'\$')
        else:
            in_math = not in_math
            has_math = True
            parts.append('$')
        cursor = mark.end()
    if in_math:
        raise ValueError(ERROR)
    parts.append(_plain(value[cursor:]))
    text = ''.join(parts)
    return (text if has_math else text.replace(r'\$', '$')), has_math


def check_caption(value):
    # Titles and legends are composed independently by the browser and PNG exporter.
    text, math = prepare_label(value)
    if math or value != text:
        raise ValueError('Use Unicode for mathematical notation in the headline, title or key. '
                         'Place typeset equations inside the drawing.')


@lru_cache(maxsize=256)
def svg_math(text, size, weight):
    """Produce a self-contained glyph path with an advance width in SVG units."""
    font = FontProperties(family='DejaVu Sans', size=size, weight=weight)
    outline = TextPath((0, 0), text, size=size, prop=font, usetex=False)
    advance, height, depth = TextToPath().get_text_width_height_descent(text, font, ismath=True)
    letters = {Path.MOVETO:'M', Path.LINETO:'L', Path.CURVE3:'Q', Path.CURVE4:'C', Path.CLOSEPOLY:'Z'}
    pieces = []
    for coords, code in outline.iter_segments(curves=True, simplify=False):
        pieces.append(letters[code])
        if code != Path.CLOSEPOLY:
            pieces.append(' '.join(format(x, '.5g') for x in coords))
    return ' '.join(pieces), advance, height, depth
