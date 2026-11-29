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

    def test_structured_state_panel_streams_with_derived_height(self):
        command = dict(op='panel', kind='state-rows', id='trace', title='Follow the Transfer',
                       columns=['Left', 'Right'], rows=[['Before', [6,4]], ['After', [4,6], 1]],
                       height=55)
        encoded = json.dumps(command)
        event = next(events([encoded[:21], encoded[21:]]))
        self.assertEqual(event['command']['height'], 202)
        self.assertEqual(event['command']['span'], 'full')
        root = ElementTree.fromstring(event['svg'])
        self.assertEqual(root.get('viewBox'), '0 0 1000 202')
        self.assertEqual([r.get('stroke-width') for r in root.findall('{*}rect')], ['1','1','1','3'])
        wide = dict(command, columns=['Read','Address','Line','Tag','Hit?','Cache After','Misses'],
                    rows=[['Start',['—']*7],['Read 1',[1,'0x00',0,0,'No',0,1]]])
        text = {t.text: t.attrib for t in ElementTree.fromstring(render(wide)).findall('{*}text')}
        self.assertEqual(text['Cache']['x'], text['After']['x'])
        self.assertLess(float(text['Cache']['y']),float(text['After']['y']))
        with self.assertRaisesRegex(ValueError, 'one value per column'):
            next(events([json.dumps(dict(command, rows=[['Before',[6,4]],['Broken',[1]]]))]))

    def test_sampled_alias_at_every_clock_tick_and_shift_error(self):
        from sampled_views import sampled
        ax=Figure().subplots()
        sampled(ax,dict(domain=[.13,.63],period=.1,waveHz=2))
        main,lower=ax.child_axes
        first,second=[c.get_offsets() for c in main.collections]
        np.testing.assert_allclose(first,second,atol=1e-12)
        self.assertEqual(len(first),6)
        self.assertIn('10 Hz',lower.get_xlabel())
        np.testing.assert_allclose(lower.collections[-1].get_offsets()[:,1],0,atol=1e-12)

        ax=Figure().subplots()
        sampled(ax,dict(domain=[0,1],times=[0,.25],offset=.02,
                        series=[dict(expr='sin(2*pi*x)',label='Signal')]))
        _,first_window,second_window=ax.child_axes
        self.assertEqual(first_window.get_ylim(),second_window.get_ylim())
        residual=[window.collections[-1].get_offsets()[0,1] for window in (first_window,second_window)]
        np.testing.assert_allclose(residual,[np.sin(.04*np.pi),np.cos(.04*np.pi)-1])
        with self.assertRaises(ValueError):
            sampled(ax,dict(domain=[0,1],times=[.25,.2],series=[dict(expr='x',label='Rate')]))

    def test_links_keep_nodes_fixed_and_mark_only_changed_edges(self):
        from relationship_views import links
        data=dict(nodes=['A','B','X','Y'],states=[
            dict(label='Before',edges=[['A','X'],['B','X']]),
            dict(label='After',edges=[['A','Y'],['B','X']])])
        ax=Figure().subplots()
        links(ax,data)
        before,after=ax.child_axes
        positions=lambda band:{t.get_text():t.get_position() for t in band.texts if t.get_text() in data['nodes']}
        self.assertEqual(positions(before),positions(after))
        self.assertEqual(len(before.patches),2)
        self.assertEqual(sum(p.get_linestyle()=='--' for p in before.patches),1)
        self.assertTrue(all(p.get_linestyle()=='-' for p in after.patches))
        with self.assertRaises(ValueError):
            links(ax,dict(data,states=[dict(label='Invalid',edges=[['A','Z']])]))

    def test_pilot_payload_and_vector_fallback_use_normal_parser(self):
        payload=dict(title='Mappings',nodes=['A','B'],states=[dict(label='Before',edges=[['A','B']])])
        result=next(events([json.dumps(payload)],payload_kind='links'))
        self.assertEqual(result['command']['kind'],'links')
        self.assertEqual(result['command']['id'],'main')
        with self.assertRaises(ValueError):
            next(events([json.dumps(payload)]))
        descriptive=dict(payload,op='links',kind='graph',id='m')
        self.assertEqual(next(events([json.dumps(descriptive)],payload_kind='links'))['command']['kind'],'links')
        with self.assertRaises(ValueError):
            next(events([json.dumps(dict(descriptive,kind='tree'))],payload_kind='links'))
        custom=dict(kind='vector',title='Geometry',program='fig.circle(2,2,1);')
        self.assertEqual(next(events([json.dumps(custom)],payload_kind='sampled'))['command']['kind'],'vector')

    def test_node_contents_and_lifetime_share_stable_positions(self):
        from relationship_views import links
        nodes=['reader','old','new']
        first=dict(label='Before',edges=[['reader','old']],absent=['new'],values={'old':'17'})
        second=dict(label='After',edges=[['reader','new']],values={'old':'17','new':'22'})
        ax=Figure().subplots()
        links(ax,dict(nodes=nodes,states=[first,second]))
        labels=[{t.get_text():t.get_position() for t in band.texts} for band in ax.child_axes]
        self.assertNotIn('new',labels[0])
        self.assertEqual(labels[0]['old'],labels[1]['old'])
        self.assertEqual(labels[0]['17'],labels[1]['17'])
        self.assertEqual(labels[1]['new'][0],labels[1]['22'][0])
        with self.assertRaises(ValueError):
            links(ax,dict(nodes=nodes,states=[dict(first,edges=[['reader','new']])]))
        with self.assertRaises(ValueError):
            links(ax,dict(nodes=nodes,states=[dict(first,values={'new':'22'})]))

    def test_cohort_keeps_selected_counts_when_changing_denominators(self):
        from cohort_view import cohort
        from matplotlib.patches import Rectangle
        ax=Figure().subplots()
        spec=dict(population='Incoming',selection='Misses',groups=[
            dict(label='Reads',total=180,selected=9),dict(label='Writes',total=20,selected=6)])
        cohort(ax,spec)
        bars=[p.get_width() for p in ax.patches if isinstance(p,Rectangle)]
        np.testing.assert_allclose(bars,np.array([1,9/200,9/15,6/200,6/15])*.94)
        spec['groups'][1]['selected']=21
        with self.assertRaises(ValueError):
            cohort(ax,spec)
        for group in spec['groups']:
            group['selected']=0
        ax=Figure().subplots()
        cohort(ax,spec)
        self.assertIn('Empty selection',[label.get_text() for label in ax.texts])

    def test_cohort_routes_account_for_both_destinations(self):
        from cohort_view import cohort
        spec = dict(population='Incoming', selection='Forwarded', destinations=['Stay', 'Go'],
                    focus='B', groups=[dict(label='A',total=90,selected=5),
                                       dict(label='B',total=10,selected=5)])
        def labels():
            ax = Figure().subplots()
            cohort(ax, spec)
            return {text.get_text() for text in ax.texts}
        self.assertTrue({'90','10','85 of 90 A · 94.4%','5 of 10 B · 50%',
                         '10%  (10/100)','50%  (5/10)'}.issubset(labels()))
        spec['selection'] = 'Bottles sent to a person for inspection'
        for group in spec['groups']:
            group['selected'] = 0
        self.assertIn('No items', labels())
        spec['focus'] = 'absent'
        with self.assertRaises(ValueError):
            labels()

    def test_destination_highlight_is_neutral_unless_explicitly_colored(self):
        from cohort_view import cohort
        from figures import tone
        from matplotlib.colors import to_hex
        spec = dict(population='Messages', selection='Forwarded', destinations=['Local', 'Forwarded'],
                    groups=[dict(label='A', total=3, selected=1), dict(label='B', total=2, selected=1)])
        for overrides, expected in [({}, 'neutral'), ({'selectedTone': 'red'}, 'red')]:
            ax = Figure().subplots()
            cohort(ax, dict(spec, **overrides))
            destination = ax.patches[-1]
            self.assertEqual((to_hex(destination.get_facecolor()), to_hex(destination.get_edgecolor())),
                             tone(expected))

    def test_linear_prediction_ruler_includes_both_tangent_intercepts(self):
        from linearization_view import linearization
        ax=Figure().subplots()
        linearization(ax,dict(domain=[-1,3],expr='x^2-1',at=[.05,1.5]))
        first,second,ruler=ax.child_axes
        self.assertEqual(first.get_ylim(),second.get_ylim())
        hits=[ruler.collections[i].get_offsets()[0,0] for i in (1,3)]
        np.testing.assert_allclose(hits,[10.025,1.5-1.25/3])
        self.assertGreater(ruler.get_xlim()[1],max(hits))
        ax=Figure().subplots()
        linearization(ax,dict(domain=[0,1],expr='2',at=[.5],target=1))
        self.assertTrue(any('no crossing' in a.get_text() for a in ax.child_axes[-1].texts))
        with self.assertRaises(ValueError):
            linearization(ax,dict(domain=[-1,1],expr='abs(x)',at=[0]))

    def test_weighted_intervals_skip_zero_mass_and_resolve_exact_boundaries(self):
        from partition_view import partition
        for layout in ('strip','steps'):
            for draw,expected in [(0,'A'),(.2999,'A'),(.3,'C'),(.999,'C')]:
                ax=Figure().subplots()
                partition(ax,dict(bins=[dict(label='A',weight=.3),dict(label='B',weight=0),
                                        dict(label='C',weight=.7)],draw=draw,layout=layout))
                result=ax.texts[-1].get_text()
                self.assertTrue(result.endswith('→  '+expected) or result.startswith(expected+' when '),result)
        for invalid in (-.01,1):
            with self.assertRaises(ValueError):
                partition(Figure().subplots(),dict(bins=[dict(label='A',weight=1),dict(label='B',weight=2)],draw=invalid))

    def test_steps_label_both_decisive_cuts_when_axis_is_crowded(self):
        from partition_view import partition
        bins=[dict(label=k,weight=w) for k,w in zip('ABCD',[46,3,2,49])]
        for draw,result in [(.48,'B when 0.46 ≤ draw < 0.49'),(.49,'C when 0.49 ≤ draw < 0.51')]:
            ax=Figure().subplots()
            partition(ax,dict(bins=bins,draw=draw))
            labels=[t.get_text() for t in ax.texts]
            self.assertIn(result,labels)
            self.assertIn('0.49',labels)
            self.assertIn('0.46' if draw==.48 else '0.51',labels)

    def test_computed_thresholds_require_a_crossed_observation_for_a_changed_prediction(self):
        from threshold_view import threshold_data,threshold_headline
        panel=dict(classes=[dict(label='Low',values=[1,2,3,4]),dict(label='High',values=[9,10])])
        labels,samples,cuts,errors=threshold_data(dict(panel,cutoffs=[6.5,5]))
        self.assertEqual(errors,[[],[]])
        self.assertIn('Same Predictions',threshold_headline(dict(panel,cutoffs=[6.5,5])))
        _,_,_,errors=threshold_data(panel)
        self.assertEqual([len(e) for e in errors],[0,1])
        _,_,_,errors=threshold_data(dict(panel,cutoffs=[4,9]))
        self.assertEqual(errors,[[(4,0)],[]])

    def test_threshold_key_spaces_entries_by_their_width(self):
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from threshold_view import threshold
        fig=Figure(figsize=(9,4.2))
        canvas=FigureCanvasAgg(fig)
        ax=fig.add_axes([.025,.04,.95,.92])
        threshold(ax,dict(classes=[dict(label='Ventilation needed',values=[1,2,4]),
                                   dict(label='OK',values=[6,8,9])]))
        canvas.draw()
        renderer=canvas.get_renderer()
        key=ax.artists[0].get_child()
        bounds=[entry.get_window_extent(renderer) for entry in key.get_children()]
        gaps=[b.x0-a.x1 for a,b in zip(bounds,bounds[1:])]
        self.assertAlmostEqual(*gaps,places=1)
        heading=ax.child_axes[0].texts[0]
        self.assertGreater(bounds[0].y0,heading.get_window_extent(renderer).y1+8)
        self.assertEqual([r.texts[0].get_text() for r in ax.child_axes],
                         ['Predict Ventilation needed below 5','Predict Ventilation needed below 3'])
