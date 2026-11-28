import random
import unittest

from spatial_views import inside, layout, overlaps


class SpatialTests(unittest.TestCase):
    def test_projected_cell_labels_clear_all_four_edges(self):
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
        from figures import layers3d
        fig=Figure(figsize=(9,4.5))
        canvas=FigureCanvasAgg(fig)
        ax=fig.add_axes([.73,.32,.206,.39])
        layers=[[['0 · A','1 · B'],['2 · –','3 · split']],[['4 · –','5 · –'],['6 · –','7 · –']]]
        layers3d(ax,{'layers':layers})
        canvas.draw()
        for k in range(2):
            for j in range(4):
                face=ax.patches[8*k+4+j]
                boundary=face.get_path().transformed(face.get_transform())
                label=ax.texts[4*k+j].get_window_extent(canvas.get_renderer()).padded(1)
                self.assertTrue(all(boundary.contains_points(label.corners())))

    def test_both_indexes_match_direct_search(self):
        rng=random.Random(142)
        for _ in range(250):
            points={k:[rng.random(),rng.random()] for k in 'ABCDEFGH'}
            bounds=sorted([rng.random(),rng.random()]), sorted([rng.random(),rng.random()])
            xs,ys=bounds
            spec={'points':points,'windows':{'R':[[xs[0],ys[0]],[xs[1],ys[1]]]},
                  'views':[{'name':'Regions','groups':[list(points)[:3],list(points)[3:]]},
                           {'name':'Cells','split':'midpoint'}]}
            coords,windows,views=layout(spec)
            region=windows[0][1]
            expected={k for k,xy in coords.items() if inside(xy,region)}
            for _,_,cells in views:
                self.assertCountEqual([k for _,ids in cells for k in ids],points)
                candidates=[k for cell,ids in cells if overlaps(cell,region) for k in ids]
                self.assertEqual({k for k in candidates if inside(coords[k],region)},expected)

    def test_coordinate_from_nested_cell_address(self):
        spec=dict(points={'P':{'cells':[3,1]}},windows={'S':[[0,0],[1,1]]},
                  views=[{'name':'grid','split':'midpoint'}],planeZ=.1)
        self.assertEqual(layout(spec)[0]['P'],(.875,.375))
        with self.assertRaises(ValueError):
            layout(dict(spec,planeZ=.3))

    def test_ties_and_coincident_points(self):
        from spatial_views import split_cells
        points={'S':(.5,.5),'T':(.5,.5)}
        occupied=[(cell,ids) for cell,ids in split_cells(points,list(points)) if ids]
        self.assertEqual(len(occupied),1)
        self.assertEqual(occupied[0][0][:2],(.5,.5))

    def test_spatial_render_preserves_authored_window_order(self):
        import figures
        from xml.etree import ElementTree
        spec=dict(kind='spatial',title='Which samples?',points={'P':[.2,.7]},
                  windows={'Z':[[.1,.6],[.3,.8]],'A':[[.6,.6],[.9,.9]]},
                  views=[{'name':'Specimen','groups':[['P']]}],planeZ=.2)
        svg=ElementTree.fromstring(figures.render(spec))
        labels=[''.join(n.itertext()) for n in svg.iter() if n.tag.endswith('}text')]
        self.assertLess(labels.index('Z'),labels.index('A'))
