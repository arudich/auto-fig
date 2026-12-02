import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET

from app import events
from figures import TONES
from harness import for_turn, input_context


def panel(rows, blocks, **extra):
    return dict(op='panel', id='main', kind='composition', headline='Trace the Changed Value',
                rows=rows, blocks=blocks, **extra)


def draw(command):
    return next(events([json.dumps(command)]))


class TestComposition(unittest.TestCase):
    def test_shared_colors_reach_native_chart_matrix_and_legend(self):
        spec=panel([['signal','table']],{
            'signal':dict(kind='frames',title='Measure the Change',frames=[{}],
                          points={'Change':[1,2,'@error']}),
            'table':dict(kind='matrix',title='Read the Difference',cols=['Residual'],
                         values=[[[2,'@error']]])
        }, roles={'error':['purple','Difference']}, numbered=True)
        event=draw(spec)
        bounds=event['command']['layoutSummary'][0]['blocks']
        self.assertEqual([cell['id'] for cell in bounds],['signal','table'])
        root=ET.fromstring(event['svg'])
        chart,matrix=root.findall('{*}svg')
        self.assertEqual(int(root.get('height')),event['command']['height'])
        self.assertEqual(chart.get('width'),str(bounds[0]['width']))
        self.assertEqual(chart.find('.//{*}circle').get('fill'),TONES['purple'][1])
        self.assertEqual(matrix.find('.//{*}rect').get('fill'),TONES['purple'][0])
        self.assertIn('Difference',' '.join(root.itertext()))

    def test_wide_block_moves_without_dropping_or_reordering_sections(self):
        spec=panel([['pairs','next','last']],{
            'pairs':dict(kind='frames',title='Compare the Same Quantities',frames=[{},{}],
                         points={'A':[1,2]}),
            'next':dict(kind='steps',items=[['Before',1],['After',2]]),
            'last':dict(kind='matrix',values=[[1,2]])
        })
        rows=draw(spec)['command']['layoutSummary']
        self.assertEqual([[b['id'] for b in r['blocks']] for r in rows],[['pairs'],['next','last']])

    def test_width_preferences_respect_each_blocks_readable_minimum(self):
        chart = dict(kind='vector', height=150, program="fig.line([10,10],[w-10,h-10])")
        table = dict(kind='matrix', values=[[1,2,3,4,5,6]])
        blocks = {'chart': chart, 'table': table}
        row = {'columns':['chart','table'], 'widths':[2,1]}
        summary = draw(panel([row], blocks))['command']['layoutSummary'][0]['blocks']
        self.assertEqual([block['width'] for block in summary], [506,420])
        blocks['table'] = dict(table, values=[[1,2]])
        summary = draw(panel([row], blocks))['command']['layoutSummary'][0]['blocks']
        self.assertEqual([block['width'] for block in summary], [618,308])
        # A model may wrap the weighted row in a row list.
        wrapped = draw(panel([[row]], blocks))['command']['layoutSummary'][0]['blocks']
        self.assertEqual([block['width'] for block in wrapped], [618,308])

    def test_weighted_overfull_rows_reflow_before_drawing(self):
        large = dict(kind='matrix', values=[list(range(9))])
        row = {'columns':['first','second'], 'widths':[9,1]}
        spec = panel([row], {'first':large,'second':large})
        summary = draw(spec)['command']['layoutSummary']
        self.assertEqual([(r['blocks'][0]['id'],r['blocks'][0]['width']) for r in summary],
                         [('first',952),('second',952)])
        row['widths'] = [9,0]
        with self.assertRaisesRegex(ValueError, 'relative width'):
            draw(spec)

    def test_weighted_row_balances_before_separating_related_blocks(self):
        chart = dict(kind='vector', height=150, program="fig.line([10,10],[w-10,h-10])")
        table = dict(kind='matrix', rows=['Reading'], cols=['Acceleration', 'Velocity', 'Position'],
                     values=[[1,2,3]])
        spec = panel([{'columns':['chart','table'], 'widths':[9,1]}], {'chart':chart,'table':table})
        rows = draw(spec)['command']['layoutSummary']
        self.assertEqual(len(rows), 1)
        self.assertEqual([block['width'] for block in rows[0]['blocks']], [463,463])

    def test_custom_blocks_receive_local_width_and_have_unique_markers(self):
        art=dict(kind='vector',height=180,program="""
            draw('arrow',{x1:10,y1:80,x2:w-10,y2:80,stroke:colors.result.ink});
            fig.text(w/2,26,'Width '+w,20,colors.result.ink);
        """)
        event=draw(panel([['before','after']],{'before':art,'after':art}, roles={'result':'teal'}))
        root=ET.fromstring(event['svg'])
        parts=root.findall('{*}svg')
        ids=[part.find('.//{*}marker').get('id') for part in parts]
        self.assertEqual(len(set(ids)),2)
        for section,ident in zip(parts,ids):
            self.assertIn('Width '+section.get('width'),' '.join(section.itertext()))
            self.assertEqual(section.find('.//{*}line').get('marker-end'),f'url(#{ident})')

    def test_invalid_plans_fail_before_any_scene_event(self):
        tile=dict(kind='matrix',values=[[1]])
        for rows, pattern in (([['a','a']],'exactly once'),([['unknown']],'exactly once')):
            with self.assertRaisesRegex(ValueError,pattern):
                draw(panel(rows,{'a':tile}))
        with self.assertRaisesRegex(ValueError,'Unknown color role'):
            draw(panel([['a']],{'a':dict(kind='matrix',values=[[[1,'@other']]])}))

    def test_compact_contract_describes_the_layout_field_and_role_reuse(self):
        contract=for_turn(input_context([],[],'Explain the flow. Use the composition API.'))
        self.assertIn('"kind":"composition"',contract)
        self.assertIn('rows lists block IDs',contract)
        self.assertIn('"@active"',contract)
        self.assertIn('fig.space3d',contract)

    def test_compact_blocks_can_hold_one_result_or_a_short_wide_diagram(self):
        spec=panel([['diagram','rule']],{
            'diagram':dict(kind='vector',height=100,program="fig.circle(w/2,50,9,'#355f97')"),
            'rule':dict(kind='steps',items=[['Multiply',r'$A=\begin{bmatrix}1&0\\0&1\\0&0\end{bmatrix}$']])
        })
        event=draw(spec)
        diag,rule=ET.fromstring(event['svg']).findall('{*}svg')
        self.assertEqual(diag.get('height'),'100')
        self.assertGreater(int(rule.get('height')),110)

    def test_long_supporting_notes_wrap_instead_of_losing_the_figure(self):
        note = 'The first reading must stay inside the band after it settles. ' * 5
        spec = panel(['rule'], {'rule':dict(kind='steps',style='results',
                    items=[['Remaining Time','4 seconds','teal',note]])})
        root = ET.fromstring(draw(spec)['svg']).find('{*}svg')
        text = ' '.join(root.itertext())
        self.assertEqual(text.count('first reading'), 5)
        self.assertIn('4 seconds', text)

    def test_edits_refresh_data_roles_and_order_without_repeating_blocks(self):
        spec = panel([['table','check']],{
            'table':dict(kind='matrix',values=[[[
                {'$ref':'values.midpoint.0'},'@observed']]]),
            'check':dict(kind='vector',height=90,data={'$ref':'values'},
                         program="fig.text(w/2,40,'Value '+data.midpoint[0],22,colors.observed.ink)")
        }, roles={'observed':['teal','Measured']}, data={'values':{'midpoint':[7]}})
        original = draw(spec)
        changes = dict(op='editComposition',id='main',
                       set=dict(roles={'observed':'purple'},data={'values':{'midpoint':[12]}},
                                rows=[['check'],['table']]),
                       blocks={'table':{'title':'Read the Measurement'}})
        revised = next(events([json.dumps(changes)], scene=[original['command']]))
        self.assertEqual(revised['command']['roles']['observed'],['purple','Measured'])
        self.assertEqual(revised['command']['blocks']['check'],spec['blocks']['check'])
        self.assertEqual([row['blocks'][0]['id'] for row in revised['command']['layoutSummary']],['check','table'])
        root = ET.fromstring(revised['svg'])
        diagram, matrix = root.findall('{*}svg')
        self.assertEqual(diagram.find('.//{*}text').text,'Value 12')
        self.assertEqual(diagram.find('.//{*}text').get('fill'),TONES['purple'][1])
        self.assertEqual(matrix.find('.//{*}text').text,'12')
        self.assertEqual(matrix.find('.//{*}rect').get('fill'),TONES['purple'][0])
        self.assertEqual(spec['data']['values']['midpoint'],[7])
        self.assertIn('editComposition',for_turn(input_context([], [original['command']], 'Make the measurement purple.')))

    def test_dangling_reference_or_removed_block_rejects_the_whole_edit(self):
        spec = panel(['table'],{'table':dict(kind='matrix',values={'$ref':'values'})},data={'values':[[1]]})
        before = draw(spec)['command']
        for changes,error in (
            ({'blocks':{'table':None}},'1–8 blocks'),
            ({'blocks':{'table':{'values':{'$ref':'missing'}}}},'Unknown shared data path'),
            ({'set':{'data':{'values':{'$ref':'values'}}}},'literal JSON')
        ):
            update = dict(op='editComposition',id='main',**changes)
            with self.assertRaisesRegex(ValueError,error):
                next(events([json.dumps(update)], scene=[before]))
        self.assertEqual(before['blocks'],spec['blocks'])

    def test_vector_block_can_receive_the_entire_shared_data_object(self):
        block=dict(kind='vector',height=99,data={'$ref':''},program="""
            draw('polygon',{points:'30,30 90,45 30,60',fill:colors.blue.fill,
                 stroke:colors.blue.ink,'stroke-width':2,'paint-order':'stroke'});
            fig.text(125,45,data.label,19,colors.blue.ink,'start');
        """)
        spec=panel(['witness'],{'witness':block},data={'label':'Shared Value'})
        root=ET.fromstring(draw(spec)['svg'])
        self.assertEqual(root.find('.//{*}polygon').get('paint-order'),'stroke')
        self.assertIn('Shared Value',' '.join(root.itertext()))

    def test_reading_order_can_be_nested_and_is_saved_in_canonical_form(self):
        spec = panel(None, {'a':dict(kind='matrix',values=[[2]])})
        del spec['rows']
        spec['composition'] = {'rows':[['a']]}
        result = draw(spec)['command']
        self.assertEqual(result['rows'],[['a']])
        self.assertNotIn('composition',result)
        spec['rows'] = [['b']]
        with self.assertRaisesRegex(ValueError,'one reading order'):
            draw(spec)

    def test_matched_custom_views_can_share_roles_inside_one_block(self):
        art=dict(kind='vector',height=200,views=[{'label':'Before','value':2},{'label':'After','value':5}],
                 program="fig.text(w/2,74,'Reading '+view.value,20,colors.mark.ink)")
        spec=panel(['comparison'],{'comparison':art},roles={'mark':'orange'})
        graph=ET.fromstring(draw(spec)['svg']).find('{*}svg')
        views=graph.findall('{*}svg')
        self.assertEqual(len(views),2)
        self.assertEqual(views[0].get('width'),views[1].get('width'))
        values=[view.find('{*}text') for view in views]
        self.assertEqual([node.text for node in values],['Reading 2','Reading 5'])
        self.assertTrue(all(node.get('fill')==TONES['orange'][1] for node in values))

    def test_custom_art_receives_palette_and_dimensions_in_both_entry_points(self):
        art=dict(kind='vector',height=180,program="""
            const h=17;
            fig.text(w/2,h+40,'Sampling',21,colors.blue.ink);
        """)
        external=draw(dict(art,op='panel',id='top',headline='Sampling a Curve'))
        internal=draw(panel([['art']],{'art':art}))
        for output in (external,internal):
            label=ET.fromstring(output['svg']).find('.//{*}text')
            self.assertEqual(label.text,'Sampling')
            self.assertEqual(label.get('fill'),TONES['blue'][1])

    def test_flow_renders_the_same_roles_in_nodes_and_routes(self):
        spec = panel(['choose'], {'choose':dict(kind='flow',direction='across',
            stages=['source',['accept','hold'],'merge'],
            nodes={'source':'Read the Next Record','accept':['Accept','@accepted'],
                   'hold':'Check the Limit','merge':['Write the Update','@accepted']},
            links=[['source','accept','Room available'],['source','hold','Limit reached'],
                   ['accept','merge'],['hold','merge','Try again']])},
            roles={'accepted':['teal','Accepted']})
        output = draw(spec)
        root=ET.fromstring(output['svg'])
        graph=root.find('{*}svg')
        self.assertEqual(len(graph.findall('.//{*}line[@marker-end]')),4)
        self.assertIn(TONES['teal'][0],{node.get('fill') for node in graph.findall('{*}rect')})
        self.assertIn(TONES['teal'][1],{edge.get('stroke') for edge in graph.findall('.//{*}line[@marker-end]')})
        self.assertIn('Room available',' '.join(graph.itertext()))

    def test_flow_checks_stage_membership_and_direction(self):
        block=dict(kind='flow',stages=['a','b','c'],nodes={'a':'First','b':'Next','c':'Last'},links=[['a','c']])
        with self.assertRaisesRegex(ValueError,'next stage'):
            draw(panel(['flow'],{'flow':block}))

    def test_neighboring_automatic_flows_share_a_reading_axis(self):
        short=dict(kind='flow',stages=['a','c'],nodes={'a':'Start','c':'Finish'},links=[['a','c']])
        long=dict(kind='flow',stages=['a','b','c'],
                  nodes={'a':'Start','b':'Resolve','c':'Finish'},links=[['a','b'],['b','c']])
        root=ET.fromstring(draw(panel([['short','long']],{'short':short,'long':long}))['svg'])
        for body in root.findall('{*}svg'):
            first=body.find('.//{*}line[@marker-end]')
            self.assertEqual(first.get('x1'),first.get('x2'))
            self.assertLess(float(first.get('y1')),float(first.get('y2')))

    def test_network_views_preserve_positions_and_connect_exact_named_vertices(self):
        block=dict(kind='graph',nodes={
            'before':[0,1,'@input','Source'],'next':[2,1,'neutral','Store'],
            'remove':[1,0,'orange','Cache']
        },links=[['before','next','Read','@input'],['next','before','Reply'],
                 ['before','remove','Old route']],
            views=[{'label':'Before'},{'label':'After','hide':['remove']}])
        fig=ET.fromstring(draw(panel(['graph'],{'graph':block},roles={'input':'teal'}))['svg']).find('{*}svg')
        labels=[node for node in fig.findall('{*}text') if node.text=='Source']
        self.assertEqual(len(labels),2)
        self.assertEqual(labels[0].get('y'),labels[1].get('y'))
        self.assertEqual(labels[0].get('fill'),TONES['teal'][1])
        self.assertEqual(len(fig.findall('.//{*}line[@marker-end]')),5)
        self.assertEqual([node.text for node in fig.findall('{*}text')].count('Cache'),1)

    def test_network_grouping_and_recoloring_are_local_to_each_view(self):
        block=dict(kind='graph',nodes={'A':[0,1,'blue'],'B':[1,1,'blue'],'C':[2,0,'neutral']},
            links=[['A','B'],['B','C']],
            views=[{'label':'Extract','groups':[[['A','B'],'Input Group','blue']]},
                   {'label':'Assign','groups':[[['A','B','C'],'Joined Group','teal']],
                    'colors':{'A':'teal'}}])
        root=ET.fromstring(draw(panel(['network'],{'network':block}))['svg'])
        matched=[t for t in root.findall('.//{*}text') if t.text=='A']
        self.assertEqual([t.get('fill') for t in matched],[TONES['blue'][1],TONES['teal'][1]])
        self.assertIn('Joined Group',' '.join(root.itertext()))
        self.assertEqual(len(root.findall('.//{*}rect[@opacity]')),2)

    def test_matrix_brackets_and_links_stay_outside_data_cells(self):
        block=dict(kind='matrix',sparse=True,cols=['A','B','C'],values=[[1,2,None],[None,None,3],[None,None,6]],
                   groups=[[0,0,1,'Sum Inputs','@kept'],[0,1,2,'Candidate Slots','neutral']],
                   links=[[[1,2],[2,2],'@kept']])
        output=draw(panel(['trace'],{'trace':block},roles={'kept':'purple'}))
        matrix=ET.fromstring(output['svg']).find('{*}svg')
        cells=[node for node in matrix.findall('{*}rect') if node.get('rx')=='4']
        connection=matrix.find('.//{*}line[@marker-end]')
        self.assertEqual(len(cells),4)
        self.assertEqual(connection.get('stroke'),TONES['purple'][1])
        self.assertGreater(float(connection.get('y1')),float(cells[-2].get('y'))+float(cells[-2].get('height')))
        self.assertLess(float(connection.get('y2')),float(cells[-1].get('y')))
        self.assertIn('Sum Inputs',' '.join(matrix.itertext()))

    def test_spans_share_matrix_columns_and_results_have_distinct_emphasis(self):
        matrix=dict(kind='matrix',cols=['1','2','3'],values=[
            [[8,'teal',2],4],
            [1,2,3],
        ])
        result=dict(kind='steps',style='results',items=[['Average',4,'blue'],['Maximum',8,'teal']])
        svg=ET.fromstring(draw(panel([['matrix'],['result']],{'matrix':matrix,'result':result}))['svg'])
        grid,summary=svg.findall('{*}svg')
        sizes=[float(cell.get('width'))+3 for cell in grid.findall('{*}rect')]
        self.assertAlmostEqual(sizes[0],2*sizes[1])
        self.assertAlmostEqual(sizes[1],sizes[2])
        self.assertFalse(summary.findall('.//{*}line[@marker-end]'))
        self.assertEqual({t.get('font-size') for t in summary.findall('{*}text')},{'20','29'})

    def test_results_reserve_large_type_for_short_outcomes(self):
        statement='The smaller interval needs more evaluations because its two local estimates differ by more.'
        result=dict(kind='steps',style='results',items=[['Outcome',12,'teal','Measured in milliseconds'],
                                                        ['Reason',statement,'neutral']])
        svg=ET.fromstring(draw(panel(['result'],{'result':result}))['svg'])
        labels=svg.find('{*}svg').findall('{*}text')
        self.assertEqual([node.text for node in labels if node.get('font-size')=='29'],['12'])
        self.assertIn('Measured in milliseconds',[node.text for node in labels if node.get('font-size')=='17'])

    def test_anchored_callouts_fit_inside_a_short_local_diagram(self):
        art=dict(kind='vector',height=115,program="""
            fig.line([20,60],[w-20,60],colors.neutral.ink,3);
            fig.text(w-20,52,'Reserved',18,colors.black.ink,'end');
            fig.callout([w-18,61],'Measured Point',colors.teal.ink);
            fig.callout([w-30,65],'Reference',colors.blue.ink);
        """)
        event=draw(panel([['anchor','nearby']],{
            'anchor':art,'nearby':dict(kind='matrix',values=[[2]])
        }))
        root=ET.fromstring(event['svg']).find('{*}svg')
        labels={label.text:label for label in root.findall('.//{*}text')}
        from vector_labels import text_box
        from evidence_frames import box_overlaps

        bounds=[text_box(label.attrib,label.text) for label in labels.values()]
        self.assertEqual(set(labels),{'Reserved','Measured Point','Reference'})
        self.assertTrue(all(0 <= a < c <= float(root.get('width')) and 0 <= b < d < 115 for a,b,c,d in bounds))
        self.assertFalse(any(box_overlaps(a,b) for i,a in enumerate(bounds) for b in bounds[i+1:]))

    def test_layout_and_render_can_measure_novel_math_in_parallel(self):
        def label(n):
            spec=panel(['data'],{'data':dict(kind='matrix',values=[[f'$x_{{{n}}}+y^2$']])})
            return ET.fromstring(draw(spec)['svg']).find('.//{*}g[@role="img"]').get('aria-label')

        with ThreadPoolExecutor(6) as pool:
            outputs=list(pool.map(label,range(48)))
        self.assertEqual(len(set(outputs)),48)

    def test_long_math_cell_wraps_clauses_inside_its_column(self):
        values=[[None]*7+[r'$a_1\to 6,\;a_2\to 6,\;a_3\to 6$']]
        spec=panel(['trace'],{'trace':dict(kind='matrix',values=values,sparse=True)})
        block=ET.fromstring(draw(spec)['svg']).find('{*}svg')
        labels=block.findall('.//{*}g[@role="img"]')
        self.assertEqual(len(labels),3)
        self.assertIn(r'a_3\to 6',labels[-1].get('aria-label'))
        self.assertGreater(int(block.get('height')),80)

    def test_text_width_can_reflow_a_row_after_geometric_minima_fit(self):
        values=[['ObservationVariance',2,3,4]]
        spec=panel([['wide','contrast']],{
            'wide':dict(kind='matrix',values=values),
            'contrast':dict(kind='matrix',values=[[1,2,3,4]])
        })
        summary=draw(spec)['command']['layoutSummary']
        self.assertEqual([[block['id'] for block in row['blocks']] for row in summary],[['wide'],['contrast']])

    def test_a_large_witness_can_sit_alongside_a_stack_of_short_blocks(self):
        spec=panel([['chart',['setup','result']],['next']],{
            'chart':dict(kind='frames',points={'Witness':[1,3]},frames=[{}]),
            'setup':dict(kind='matrix',values=[[1,2]]),
            'result':dict(kind='steps',style='results',items=[['Final',3]]),
            'next':dict(kind='matrix',values=[['Check',3]])
        })
        event=draw(spec)
        big,dependent=event['command']['layoutSummary']
        chart,setup,result=big['blocks']
        self.assertEqual([chart['id'],setup['id'],result['id']],['chart','setup','result'])
        self.assertEqual(chart['y'],setup['y'])
        self.assertEqual(setup['x'],result['x'])
        self.assertGreater(result['y'],setup['y']+setup['height'])
        self.assertGreater(dependent['top'],max(block['y']+block['height'] for block in big['blocks']))
