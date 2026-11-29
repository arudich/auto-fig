import json
import unittest
from xml.etree import ElementTree as ET

from app import events
from figures import render


def panel(kind, label):
    if kind == 'vector':
        return dict(op='panel', id='p', title='Signal', kind=kind, data={'label': label},
                    program="draw('text',{x:140,y:80,'text-anchor':'middle'}, data.label)")
    return dict(op='panel', id='p', title='Signal', kind='array', values=[label])


class DisplayMathTests(unittest.TestCase):
    def test_annotations_render_above_and_below_a_factored_expression(self):
        from math_labels import svg_math
        under = r'$x=x_0-\underbrace{\frac{v^\top b}{1+v^\top u}}_{\text{coefficient}}u$'
        over = r'$x=x_0-\overbrace{\frac{v^\top b}{1+v^\top u}}^{\text{coefficient}}u$'
        _, width, under_height, depth = svg_math(under,22,700)
        _, other_width, over_height, over_depth = svg_math(over,22,700)
        self.assertAlmostEqual(width,other_width)
        self.assertGreater(min(under_height,over_height),35)
        self.assertGreater(depth,over_depth)
        group=ET.fromstring(render(panel('vector',under))).find('.//{*}g[@role="img"]')
        self.assertEqual(group.get('aria-label'),under)
        with self.assertRaisesRegex(ValueError,'braced expression'):
            render(panel('vector',r'$x=\underbrace x$'))

    def test_vector_formula_can_include_a_matrix_and_surrounding_terms(self):
        label=r'$R=\frac15\begin{pmatrix}3&4\\-4&3\end{pmatrix},\quad RA$'
        svg=ET.fromstring(render(panel('vector',label)))
        group=svg.find('.//{*}g[@role="img"]')
        self.assertIn(r'\begin{pmatrix}',group.get('aria-label'))
        self.assertGreater(len(group.find('{*}path').get('d')),400)
        with self.assertRaisesRegex(ValueError,'rectangular math matrix'):
            render(panel('vector',r'$\begin{bmatrix}1&2\\3\end{bmatrix}$'))

    def test_typeset_bodies_and_reject_invalid_commands_before_display(self):
        for kind in ('array', 'vector'):
            for label in (r'$\frac{a}{b}$', r'\(z^2\)', r'\[u_{i}\]', r'\frac{x}{y}', 't_{3}',
                          r'$C\le 1$', r'$D\ge 0$', r'$x\ne y$', r'$\mathbf\theta$',
                          r'$\bm{\theta}$', r'$\boldsymbol \pi$', r'$\frac12$',
                          r'$s=b\bmod 4$', r'$b\pmod{4}$', r'$\tfrac12$', r'$\dfrac{1}{2}$'):
                with self.subTest(kind=kind, label=label):
                    svg = ET.fromstring(render(panel(kind, label)))
                    # ElementTree excludes SVG comments containing the source equation.
                    self.assertNotIn(label, ''.join(svg.itertext()))
                    if kind == 'vector':
                        self.assertIsNotNone(svg.find('.//{*}path[@d]'))
                    else:
                        self.assertTrue(svg.findall('.//{*}tspan'))
            for broken in (r'$\undefined{x}$', r'\frac{u}{', '$x', r't_{3'):
                with self.subTest(kind=kind, broken=broken), self.assertRaises(ValueError):
                    next(events([json.dumps(panel(kind, broken))]))

    def test_plain_text_and_simple_commands(self):
        for kind in ('array', 'vector'):
            for incoming, expected in ((r'\alpha', 'α'), ('$5 to $10', '$5 to $10'),
                                       ('x_train', 'x_train'), (r'C:\bin\run', r'C:\bin\run')):
                with self.subTest(kind=kind, incoming=incoming):
                    svg = ET.fromstring(render(panel(kind, incoming)))
                    self.assertIn(expected, ''.join(svg.itertext()))

    def test_streaming_caption_edits_validate_before_replacing_the_panel(self):
        for field in ('title', 'headline', 'key'):
            old = panel('vector', 'OK')
            edit = dict(op='caption', id='p', field=field, text=r'$\sqrt{x}$')
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Unicode'):
                next(events([json.dumps(edit)], scene=[old]))
