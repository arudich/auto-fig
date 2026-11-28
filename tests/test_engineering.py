import json
import unittest
from xml.etree import ElementTree

import numpy as np
from matplotlib.figure import Figure
from app import events
from figures import accumulation, linear_map, render, schedule
from vector_panel import vector


class EngineeringFigures(unittest.TestCase):
    def test_svd_tracks_actual_matrix_images(self):
        matrix=np.array([[2.,1.],[0.,1.]])
        ax=Figure().subplots()
        linear_map(ax,dict(matrix=matrix.tolist(),basis='principal'))
        def tips(chart):
            return np.array([c.get_offsets()[0] for c in chart.collections]).T
        start,aligned,stretched,end=[tips(chart) for chart in ax.child_axes]
        np.testing.assert_allclose(end,matrix@start)
        np.testing.assert_allclose(start.T@start,np.eye(2),atol=1e-12)
        np.testing.assert_allclose(end.T@end,stretched.T@stretched,atol=1e-12)
        np.testing.assert_allclose(aligned,np.eye(2))
        for matrix in [[[0,0],[0,0]],[[1,2],[2,4]],[[1,0],[0,-1]]]:
            self.assertIn('length',render(dict(kind='linear-map',basis='principal',title='Map',matrix=matrix)))

    def test_signed_accumulation_at_interior_and_endpoints(self):
        for at in (0,.373,1):
            ax=Figure().subplots()
            accumulation(ax,dict(expr='-2*x',domain=[0,1],at=at,x='s',rate='Rate',total='Total'))
            mark=ax.child_axes[1].collections[-1].get_offsets()[0]
            np.testing.assert_allclose(mark,[at,-at**2],atol=1e-10)
        with self.assertRaises(ValueError):
            render(dict(kind='accumulation',title='Rate',expr='x',domain=[0,1],at=2))

    def test_schedule_places_every_event_under_its_clock_tick(self):
        ax=Figure().subplots()
        schedule(ax,dict(tracks=[dict(label='Task',start=2,slots=['Wait','Ready'])]))
        coords={t.get_text():t.get_position() for t in ax.texts}
        self.assertEqual(coords['2'][0],coords['Wait'][0])
        self.assertEqual(coords['3'][0],coords['Ready'][0])
        with self.assertRaises(ValueError):
            schedule(ax,dict(tracks=[dict(label='A',start=12,slots=['A','B'])]))

    def test_vector_frame_grid_and_absolute_line_start(self):
        root=ElementTree.fromstring(vector(dict(program="""
          const f=fig.frame([10,20,120,60],[-1,1],[-1,1]);
          f.arrow([0,0],[1,1]); f.curve(t=>[t,t*t],-1,1,'teal',0);
          fig.grid([0,0,100,40],2,2).cell(1,0,'Work','blue',2);
          draw('line',{x:11,y:7,x2:20,y2:14});
        """)))
        self.assertEqual([float(root[0].get(k)) for k in ('x1','y1','x2','y2')],[70,50,130,20])
        self.assertEqual(len(root[2].get('points').split()),515)
        self.assertEqual(root[-2].text,'Work')
        self.assertEqual(root[-1].get('x1'),'11')

    def test_panel_shorthand_still_uses_normal_validation(self):
        cmd=dict(op='plot',id='p',title='Plot',x='x',y='y',series=[dict(label='y',expr='x^2',domain=[0,1],shade=[0,.4],mark=[.4])])
        first=next(events([json.dumps(cmd)]))
        self.assertEqual(first['command']['op'],'panel')
        self.assertIn('<svg',first['svg'])
        with self.assertRaises(ValueError):
            next(events([json.dumps(dict(cmd,op='unknown'))]))
