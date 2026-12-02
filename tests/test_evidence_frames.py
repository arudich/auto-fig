import json
import unittest
from xml.etree import ElementTree

from app import events
from figures import render
from harness import for_turn, input_context, instructions


def panel(**values):
    return dict(op='panel',id='main',kind='frames',headline='Follow the Same Points',**values)


class EvidenceFramesTests(unittest.TestCase):
    def test_band_uses_the_same_sampled_functions_on_both_sides_of_a_crossing(self):
        spec=panel(functions={'first':'x','second':'1-x'},limits=[0,1,0,1],equal=False,
                   base=[['band',['first','second',[0,1]],'Gap','teal']],frames=[{}])
        svg=ElementTree.fromstring(render(spec))
        shape=svg.find('.//{*}polygon')
        points=[tuple(map(float,p.split(','))) for p in shape.get('points').split()]
        self.assertEqual(len(points),2050)
        self.assertEqual(points[512],points[-513])
        self.assertEqual(points[0][0],points[-1][0])
        self.assertLess(points[0][1],points[-1][1])

    def test_chart_with_only_shared_marks_is_one_view(self):
        spec=panel(limits=[0,6,0,100],base=[['path',[[0,100],[6,40]],'Tank A','blue']])
        self.assertEqual(render(spec),render(dict(spec,frames=[{}])))

    def test_gap_recalculates_the_value_and_uses_the_same_role_in_both_views(self):
        spec = panel(x='Time',y='Load',limits=[0,4,0,8],equal=False,
                     roles={'reserve':'orange'}, points={'Actual':[2,2],'Limit':[2,7]},
                     base=[['gap',['Actual','Limit'],'Reserve','@reserve']],
                     frames=[{'label':'Before'},{'label':'After','move':{'Actual':[2,4]}}])
        root = ElementTree.fromstring(render(spec))
        before, after = root.findall('{*}svg')
        for view, value in ((before, 5), (after, 3)):
            label = next(t for t in view.findall('{*}text') if t.text == f'Reserve {value}')
            ties = [line for line in view.findall('{*}line[@stroke-dasharray]')
                    if line.get('stroke') == label.get('fill')]
            self.assertEqual(len(ties), 2)
            self.assertTrue(all(line.get('y1') == line.get('y2') for line in ties))
            self.assertTrue(all(abs(float(line.get('x2')) - float(line.get('x1'))) == 14 for line in ties))

    def test_gap_guard_prevents_a_diagonal_from_being_labeled_as_one_axis(self):
        spec = panel(points={'P':[0,0],'Q':[1,1]},base=[['gap',['P','Q']]],frames=[{}])
        with self.assertRaisesRegex(ValueError, 'share x or y'):
            render(spec)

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

    def test_measured_setup_and_formula_key_share_the_normal_render_path(self):
        words='Use the same initial state across the compared views. '
        command=panel(points={'A':[0,0]}, setup=words*4+r'Then test $x^2 \leq 1$.',
                      key=r'Compare the margin $\frac{1}{4}$ to the target.',
                      frames=[{'note':r'A \$100 loss is weighted by $0.01 \times 100$ each time.'}])
        result=next(events([json.dumps(command)]))
        root=ElementTree.fromstring(result['svg'])
        self.assertGreaterEqual(len(root.findall('{*}text')),2)
        self.assertEqual(int(root.get('height')),result['command']['height'])
        self.assertEqual(result['command']['key'],'')
        self.assertTrue(any('Compare the margin' in (p.get('aria-label') or '') for p in root))
        self.assertTrue(any('$100' in (p.get('aria-label') or '') for p in root.iter()))

    def test_arrow_ends_short_of_named_point_and_rotated_axis_clears_tick(self):
        root=ElementTree.fromstring(render(panel(x='Observation',y='Probability',limits=[0,1,0,.00005],
            points={'A':[.1,.00001],'B':[.9,.00001]}, frames=[{'marks':[['arrow',['A','B']]]}])))
        plot=root.find('{*}svg')
        arrow=plot.find('{*}line[@marker-end]')
        locations=[float(node.get('cx')) for node in plot.findall('{*}circle')]
        self.assertGreater(float(arrow.get('x1')),min(locations)+6)
        self.assertLess(float(arrow.get('x2')),max(locations)-7)
        tick=next(node for node in plot.findall('{*}text') if node.text=='1e-05')
        self.assertGreater(float(tick.get('x'))-12,40)

    def test_math_on_marks_and_a_long_single_axis_render_together(self):
        command=panel(x='Time relative to the first arrival in the current observation window (milliseconds)',
                      base=[['line',[[0,0],[2,0]],'$T_1=2$','blue']],
                      frames=[{'label':'Cutoff','marks':[['label',[1,.5],'$t=1$']]},
                              {'label':'Arrival'}])
        result=next(events([json.dumps(command)]))
        root=ElementTree.fromstring(result['svg'])
        plot=root.find('{*}svg')
        self.assertTrue(any(node.get('aria-label')=='$T_1=2$' for node in plot))
        self.assertTrue(any('milliseconds' in (node.text or '') for node in plot))
        self.assertFalse(any(node.get('text-anchor')=='end' for node in plot.findall('{*}text')))

    def test_curves_points_and_readouts_derive_from_one_expression(self):
        command=panel(functions={'loss':'4-4*x+3*x^2'},points={'P':['loss',1,'blue']},
                      base=[['curve',['loss',[0,1]]],['value','P','Loss']],
                      frames=[{'unlabeled':['P']},{'move':{'P':['loss',.5]},'unlabeled':['P']}])
        root=ElementTree.fromstring(next(events([json.dumps(command)]))['svg'])
        left,right=root.findall('{*}svg')
        self.assertIn('Loss 3',''.join(left.itertext()))
        self.assertIn('Loss 2.75',''.join(right.itertext()))
        self.assertEqual(left.find('{*}polyline').get('points'),right.find('{*}polyline').get('points'))

    def test_long_frame_note_gets_more_space_rather_than_rejecting_figure(self):
        command=panel(points={'P':[0,0]},frames=[
            {'note':'The free end moves further when there is no competing force. '*4+'The last line remains visible.'},
            {'note':'At equilibrium the two forces balance.'}])
        result=next(events([json.dumps(command)]))
        root=ElementTree.fromstring(result['svg'])
        self.assertIn('The last line remains visible.',' '.join(root.itertext()))
        self.assertGreater(result['command']['height'],410)

    def test_opt_in_route_uses_short_contract_and_keeps_general_default(self):
        request='Explain the two trial steps. Use data-first frames.'
        prompt=input_context([],[],request)
        self.assertEqual(json.loads(prompt)['drawing_contract'],'frames')
        reference=for_turn(prompt)
        self.assertIn('functions:',reference)
        self.assertNotIn('window-product:',reference)
        self.assertLess(len(reference),len(instructions())/3)
        default=input_context([],[],'Explain the two trial steps.')
        self.assertNotIn('drawing_contract',json.loads(default))
        self.assertEqual(for_turn(default),instructions())
        self.assertNotIn('drawing_contract',json.loads(input_context([],[],'Please do not use the frames API.')))

    def test_safe_analytic_functions_support_normalized_curves_and_rational_probes(self):
        command=panel(functions={'normalized':'x^(-2)/sqrt(4)','rational':'1/(1+x)'},
                      x='Input',frames=[{'marks':[['curve',['rational',[1,2]]],
                                                ['value',['normalized',2],'First'],
                                                ['value',['rational',2],'Second']]}])
        root=ElementTree.fromstring(next(events([json.dumps(command)]))['svg'])
        self.assertIn('First 0.125',''.join(root.itertext()))
        self.assertIn('Second 0.33333',''.join(root.itertext()))

    def test_local_point_mark_overrides_shared_dot_color(self):
        from figures import TONES
        command=panel(points={'P':[0,0],'Q':[1,1]},
                      frames=[{'unlabeled':['P','Q']},
                              {'unlabeled':['P','Q'],'marks':[['point','P','','orange']]}])
        root=ElementTree.fromstring(next(events([json.dumps(command)]))['svg'])
        before,after=root.findall('{*}svg')
        self.assertEqual([node.get('fill') for node in before.findall('{*}circle')],[TONES['blue'][1]]*2)
        self.assertEqual([node.get('fill') for node in after.findall('{*}circle')],
                         [TONES['orange'][1],TONES['blue'][1]])

    def test_long_annotations_look_beyond_local_positions(self):
        from evidence_frames import box_overlaps, place_label
        anchors=[(90,120),(260,162)]
        bounds=(48,0,940,263)
        first=(55,157,301,179)
        wall=(47,0,710,156)
        (_,box)=place_label(anchors[1],244,44,bounds,[first,wall],[])
        self.assertFalse(any(box_overlaps(box,b) for b in (first,wall)))

    def test_tracks_share_named_sample_centers_across_the_compared_states(self):
        command=panel(x='Step',points={'A':[1,3],'B':[2,5],'C':[3,4]},frames=[
            {'label':'Threshold 1','tracks':[{'label':'Mode','at':['A','B','C'],
                                              'states':['Off','On','Off']}]},
            {'label':'Threshold 2','tracks':[{'label':'Mode','at':['A','B','C'],
                                              'states':['Off','On','On']}]}])
        result=next(events([json.dumps(command)]))
        root=ElementTree.fromstring(result['svg'])
        left,right=root.findall('{*}svg')
        for view in (left,right):
            dots=[float(node.get('cx')) for node in view.findall('{*}circle')]
            rects=[node for node in view.findall('{*}rect') if node.get('height')=='20' and node.get('opacity') is None]
            centers=[float(node.get('x'))+float(node.get('width'))/2 for node in rects]
            self.assertEqual(len(centers),3)
            for x,y in zip(dots,centers):
                self.assertAlmostEqual(x,y)
        self.assertIn('OffOnOff',''.join(left.itertext()))
        self.assertIn('OffOnOn',''.join(right.itertext()))

    def test_one_plot_with_two_tracks_connects_focus_to_both_outcomes(self):
        command=panel(x='Sample',points={'A':[1,2],'B':[2,5,'purple'],'C':[3,4]},
                      base=[['path',['A','B','C']]], frames=[{
                          'unlabeled':['A','B','C'],'focus':['B'],
                          'tracks':[{'label':'Rule One','at':['A','B','C'],'states':['Wait','Run','Wait']},
                                    {'label':'Rule Two','at':['A','B','C'],'states':['Wait','Wait','Run']}]}])
        root=ElementTree.fromstring(next(events([json.dumps(command)]))['svg'])
        view=root.find('{*}svg')
        stripe=view.find('{*}rect[@opacity="0.52"]')
        center=float(stripe.get('x'))+float(stripe.get('width'))/2
        chips=[n for n in view.findall('{*}rect') if n.get('height')=='30']
        for chip in (chips[1],chips[4]):
            self.assertAlmostEqual(center,float(chip.get('x'))+float(chip.get('width'))/2)
            self.assertLess(float(chip.get('y')),float(stripe.get('y'))+float(stripe.get('height')))
        self.assertEqual(view.find('{*}polyline').get('stroke-width'),'4')
        title=next(n for n in view.findall('{*}text') if n.text=='Rule Two')
        self.assertEqual((title.get('font-size'),title.get('font-weight')),('20','700'))

    def test_coincident_observations_preserve_distinct_series_tones(self):
        from figures import TONES
        command=panel(points={'Input':[1,2,'blue'],'Output':[1,2,'teal']},frames=[{}])
        root=ElementTree.fromstring(next(events([json.dumps(command)]))['svg'])
        marks=root.find('{*}svg').findall('{*}circle')
        self.assertEqual({(m.get('cx'),m.get('cy')) for m in marks},
                         {(marks[0].get('cx'),marks[0].get('cy'))})
        self.assertEqual([m.get('fill') for m in marks],[TONES['blue'][1],TONES['teal'][1]])

    def test_one_expression_patch_updates_existing_views_and_keeps_other_fields(self):
        original=panel(functions={'y':'x^2','other':'x'},points={'P':['y',2,'teal']},
                       base=[['curve',['y',[0,3]]],['value','P','Output']],
                       frames=[{'label':'Before','unlabeled':['P']},{'label':'After','unlabeled':['P']}])
        first=next(events([json.dumps(original)]))['command']
        command={'op':'editFrames','id':'main','set':{'functions':{'y':'x^2+1'}},
                 'views':{'1':{'label':'After the Change'}}}
        result=next(events([json.dumps(command)],scene=[first]))
        self.assertEqual(result['command']['functions'],{'y':'x^2+1','other':'x'})
        self.assertEqual(result['command']['base'],first['base'])
        self.assertEqual(result['command']['frames'][0],first['frames'][0])
        self.assertEqual(first['functions']['y'],'x^2')
        self.assertEqual(' '.join(ElementTree.fromstring(result['svg']).itertext()).count('Output 5'),2)
        command['set']['functions']['y']='open(x)'
        with self.assertRaisesRegex(ValueError,'curve expression'):
            next(events([json.dumps(command)],scene=[first]))
        self.assertEqual(first['functions']['y'],'x^2')

    def test_inline_scalar_units_survive_in_a_vector_title(self):
        draft=dict(op='panel',kind='vector',id='main',height=250,headline='A Measured Box',
                   title=r'A box $0.60\,\mathrm{m}$ wide and $0.80\,\mathrm{m}$ tall',
                   program='fig.circle(30, 30, 6, "#445566");')
        exported=next(events([json.dumps(draft)]))
        self.assertEqual(exported['command']['title'],'A box 0.60 m wide and 0.80 m tall')

    def test_coordinate_tuples_and_intervals_survive_in_a_vector_caption(self):
        draft=dict(op='panel',kind='vector',id='main',height=250,headline='Grid Intersections',
                   title='From $(0, 0.35)$ to $(6, 2.75)$',
                   key='Check $[-1, 1)$ on the axis',
                   program='fig.circle(30, 30, 6, "#445566");')
        figure=next(events([json.dumps(draft)]))['command']
        self.assertEqual(figure['title'],'From (0, 0.35) to (6, 2.75)')
        self.assertEqual(figure['key'],'Check [−1, 1) on the axis')

    def test_local_add_alias_renders_the_data_and_other_unknown_fields_are_visible(self):
        original=panel(frames=[{'add':[['path',[[0,0],[1,1],[2,0]]]]}])
        event=next(events([json.dumps(original)]))
        self.assertNotIn('add',event['command']['frames'][0])
        self.assertIn('<polyline ',event['svg'])
        with self.assertRaisesRegex(ValueError,'Unknown view field'):
            next(events([json.dumps(panel(points={'A':[0,0]},frames=[{'geometry':[]}]))]))

    def test_null_optional_mark_text_can_be_skipped_to_set_the_tone(self):
        from figures import TONES
        command=panel(frames=[{'marks':[['point',[0,0],None,'orange']]}])
        root=ElementTree.fromstring(next(events([json.dumps(command)]))['svg'])
        self.assertEqual(root.find('{*}svg').find('{*}circle').get('fill'),TONES['orange'][1])

    def test_equal_scale_inset_keeps_y_title_next_to_the_coordinate_axis(self):
        command=panel(x='Input',y='Output',equal=True,limits=[0,1,0,1],
                      frames=[{'marks':[['line',[[0,0],[1,1]]]]}])
        plot=ElementTree.fromstring(next(events([json.dumps(command)]))['svg']).find('{*}svg')
        caption=next(node for node in plot.findall('{*}text') if node.text=='Output')
        ticks=[float(node.get('x')) for node in plot.findall('{*}text') if node.get('text-anchor')=='end']
        self.assertGreater(float(caption.get('x')),200)
        self.assertLess(float(caption.get('x')),min(ticks))
