import json
import unittest
from pathlib import Path
from xml.etree import ElementTree

import figures


class StaticFigures(unittest.TestCase):
    def test_examples_are_valid_vector_images_and_reuse_rendered_panels(self):
        samples=json.loads((Path(__file__).parents[1]/'web/examples.json').read_text())
        for sample in samples:
            for entry in sample['entries']:
                spec=entry['commands'][0]
                svg=figures.render(spec)
                self.assertTrue(ElementTree.fromstring(svg).tag.endswith('svg'))
                self.assertIs(svg,figures.render(dict(reversed(list(spec.items())))))

    def test_plot_uses_axis_and_series_labels(self):
        svg=figures.render(dict(kind='plot',title='Distance increases',x='Time (s)',y='Distance (m)',
                                series=[dict(label='Link tip',points=[[0,1],[2,4]])]))
        for label in ('Time (s)','Distance (m)','Link tip'):
            self.assertIn(label,svg)

    def test_ragged_matrix_fails_before_publication(self):
        with self.assertRaises(ValueError):
            figures.render(dict(kind='matrix',title='Candidate pairs',cols=['O0','O1'],rows=['L2'],values=[[1]]))

    def test_matrix_text_clears_cell_edges_and_route_arrows(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.patches import FancyArrowPatch, Rectangle
        sample=dict(rows=['North','South'],cols=['Left','Right'],
                    values=[['S: 0 + 4 = 4','3 + 1 = 4'],['4 + 0 = 4','Goal']],
                    path=[[1,0],[0,0],[0,1],[1,1]])
        fig=Figure(figsize=(5,3))
        canvas=FigureCanvasAgg(fig)
        ax=fig.subplots()
        figures.matrix(ax,sample)
        canvas.draw()
        renderer=canvas.get_renderer()
        labels={t.get_text():t.get_window_extent(renderer).padded(1) for t in ax.texts}
        cells=[p for p in ax.patches if isinstance(p,Rectangle)]
        for cell,value in zip(cells,sum(sample['values'],[])):
            bounds=cell.get_window_extent(renderer)
            self.assertTrue(all(bounds.contains(*corner) for corner in labels[value].corners()))
        for arrow in (p for p in ax.patches if isinstance(p,FancyArrowPatch)):
            shape=arrow.get_path().transformed(arrow.get_transform())
            self.assertFalse(any(shape.get_extents().overlaps(box) and shape.intersects_bbox(box,filled=False)
                                 for box in labels.values()))

    def test_matrix_trails_share_cell_coordinates_and_preserve_state_colors(self):
        from matplotlib.figure import Figure
        panel=dict(rows=['North','South'],cols=['West','East'],values=[['Past',''],['','Goal']],
                   colors={'Past':'red'},trails=[dict(label='Measured',cells=[[0,0],[1,0],[1,1]],tone='blue'),
                                                 dict(label='Estimate',cells=[[0,0],[1,1]],tone='teal',dash=True)])
        ax=Figure().subplots()
        figures.matrix(ax,panel)
        from matplotlib.colors import to_hex
        self.assertEqual(to_hex(ax.patches[0].get_facecolor()),figures.TONES['red'][0])
        actual,_,estimate,_=ax.lines
        self.assertEqual(actual.get_xydata()[[0,-1]].tolist(),estimate.get_xydata().tolist())
        self.assertEqual(estimate.get_linestyle(),'--')
        with self.assertRaisesRegex(ValueError,'indices'):
            figures.matrix(ax,dict(panel,trails=[dict(label='Outside',cells=[[0,0],[2,0]])]))

    def test_geometry_label_avoids_unrelated_line(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        fig=Figure()
        canvas=FigureCanvasAgg(fig)
        ax=fig.subplots()
        figures.geometry(ax,dict(marks=[dict(shape='line',at=[1,3],to=[9,3]),
                                         dict(shape='label',at=[4,3],label='Distance')]))
        figures.place_labels(ax)
        canvas.draw()
        path=ax.lines[0].get_path().transformed(ax.lines[0].get_transform())
        self.assertFalse(path.intersects_bbox(ax.texts[0].get_window_extent(canvas.get_renderer()),filled=False))

    def test_dense_formula_samples_and_limits(self):
        from curves import sample
        import numpy as np
        x,y=sample('cos(2*pi*x)*exp(-0.2*x)',(0,4))
        self.assertEqual(len(x),1025)
        np.testing.assert_allclose(y,np.cos(2*np.pi*x)*np.exp(-0.2*x))
        for expression in ('1/x','x**200','x.real','open("file")','exp(10000*x)'):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                sample(expression,(0,4))

    def test_tree_payload_and_invalid_parent_graph(self):
        panel=dict(kind='tree',title='Visited leaf',nodes=[
            dict(id='root'),dict(id='leaf',parent='root',value='A and B',tone='teal')])
        self.assertIn('A and B',figures.render(panel))
        panel['nodes'].append(dict(id='detached',parent='detached'))
        with self.assertRaises(ValueError):
            figures.render(panel)

    def test_layers_render_axis_names_and_cell_contents(self):
        panel=dict(kind='layers3d',title='Child addresses',layers=[[['A','B']],[['C','D']]],highlight=[0,0,1])
        svg=figures.render(panel)
        for name in 'ABCDXYZ':
            self.assertIn('>'+name+'<',svg)
        with self.assertRaises(ValueError):
            figures.render(dict(panel,highlight=[4,0,0]))
        with self.assertRaises(ValueError):
            figures.render(dict(panel,layers=[[['A','B']],[['C']]]))

    def test_coincident_geometry_labels_stay_separate_and_inside_panel(self):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        fig=Figure(figsize=(5.6,3.2))
        canvas=FigureCanvasAgg(fig)
        ax=fig.add_axes([.025,.04,.95,.92])
        figures.geometry(ax,{'marks':[dict(shape='circle',at=[.2,3],r=.09,label=k) for k in 'ABCD']})
        figures.place_labels(ax)
        canvas.draw()
        boxes=[label.get_window_extent(canvas.get_renderer()) for label in ax.texts if label.get_text()]
        self.assertEqual(len(boxes),4)
        for i,box in enumerate(boxes):
            self.assertTrue(ax.bbox.contains(*box.min) and ax.bbox.contains(*box.max))
            self.assertFalse(any(box.overlaps(other) for other in boxes[:i]))

    def test_trace_pairs_mechanism_and_result(self):
        panel=dict(kind='trace',title='Selection',view=dict(kind='array',values=['A','B']),
                   steps=[dict(label='Inspect',value='Check A'),dict(label='Result',value='Keep A')])
        svg=figures.render(panel)
        self.assertIn('Keep A',svg)
        self.assertIn('>B<',svg)

    def test_pointmap_group_encloses_members(self):
        from matplotlib.figure import Figure
        ax=Figure().subplots()
        panel=dict(points=[dict(id='P',at=[.1,.8]),dict(id='T',at=[.4,.3])],
                   groups=[dict(members=['P','T'])])
        figures.pointmap(ax,panel)
        rectangle=ax.patches[1].get_bbox()
        for obj in panel['points']:
            self.assertTrue(rectangle.contains(*obj['at']))
        with self.assertRaises(ValueError):
            figures.render(dict(panel,kind='pointmap',title='Plane',regions=[
                dict(label='R',min=[.5,.5],max=[.2,.2])]))

    def test_array_brackets_are_inclusive_and_validated(self):
        panel=dict(kind='array',title='Work group',values=['P','Q','R'])
        for bounds in ([1,1],[0,2]):
            svg=figures.render(dict(panel,brackets=[dict(range=bounds,label='Selected range')]))
            self.assertIn('Selected range',svg)
        for bounds in ([2,1],[0,3],[-1,0]):
            with self.assertRaises(ValueError):
                figures.render(dict(panel,brackets=[dict(range=bounds,label='Selected range')]))
