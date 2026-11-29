import json
import unittest
from xml.etree import ElementTree

from app import events
from figures import render


def panel(**values):
    return dict(op='panel',id='main',kind='frames',headline='Follow the Same Points',**values)


class EvidenceFramesTests(unittest.TestCase):
    def test_common_scale_and_moved_point_rewrite_edges_at_stream_boundary(self):
        command=panel(points={'A':[0,0],'B':[2,2,'teal']},
                      base=[['line',['A','B']]],
                      frames=[{'label':'Before'},{'label':'After','move':{'B':[3,1]},'focus':['B']}])
        event=next(events([json.dumps(command)]))
        root=ElementTree.fromstring(event['svg'])
        self.assertEqual(int(root.get('height')),event['command']['height'])
        self.assertEqual(event['command']['span'],'full')
        left,right=root.findall('{*}svg')
        self.assertEqual(left.get('width'),right.get('width'))
        a,b=left.find('{*}line'),right.find('{*}line')
        self.assertEqual((a.get('x1'),a.get('y1')),(b.get('x1'),b.get('y1')))
        self.assertGreater(float(b.get('x2')),float(a.get('x2')))
        self.assertGreater(float(b.get('y2')),float(a.get('y2')))
        self.assertIsNotNone(right.find('{*}line[@stroke-dasharray]'))
        self.assertTrue(all('B' in ''.join(view.itertext()) for view in (left,right)))

    def test_curve_and_projection_from_data(self):
        root=ElementTree.fromstring(render(panel(
            points={'P':[3,5],'A':[0,0],'B':[4,0]},
            frames=[{'marks':[['projection',['P','A','B'],'Residual','teal'],
                              ['curve',['x^2',[0,4]],'Boundary','blue']]}])))
        frame=root.find('{*}svg')
        line=frame.find('{*}line[@marker-end]')
        self.assertEqual(line.get('x1'),line.get('x2'))
        self.assertGreater(float(line.get('y2')),float(line.get('y1')))
        polyline=frame.find('{*}polyline')
        self.assertEqual(len(polyline.get('points').split()),1025)
        self.assertIn('Boundary',''.join(frame.itertext()))

    def test_known_invalid_inputs_fail_before_publishing(self):
        command=panel(points={'A':[0,0]}, frames=[{'label':'State'}])
        for change,pattern in (
            ({'frames':[{'move':{'B':[1,0]}}]},'named points'),
            ({'frames':[{'marks':[['projection',['A','A','A']]]}]},'distinct endpoints'),
            ({'frames':[{'marks':[['curve',['__import__(x)',[0,1]]]]}]},'curve expression'),
            ({'limits':[2,1,0,5]},'increasing'),
            ({'frames':[{'marks':[['line',['A','B']]]}]},'Unknown point'),
        ):
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,pattern):
                render(dict(command,**change))
