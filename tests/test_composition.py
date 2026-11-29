import json
import unittest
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
        self.assertIn('composition:',contract)
        self.assertIn('composition.rows',contract)
        self.assertIn('Refer to them as "@name"',contract)

    def test_compact_blocks_can_hold_one_result_or_a_short_wide_diagram(self):
        spec=panel([['diagram','rule']],{
            'diagram':dict(kind='vector',height=100,program="fig.circle(w/2,50,9,'#355f97')"),
            'rule':dict(kind='steps',items=[['Multiply',r'$A=\begin{bmatrix}1&0\\0&1\\0&0\end{bmatrix}$']])
        })
        event=draw(spec)
        diag,rule=ET.fromstring(event['svg']).findall('{*}svg')
        self.assertEqual(diag.get('height'),'100')
        self.assertGreater(int(rule.get('height')),110)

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
            ({'set':{'data':{'values':{'$ref':'values'}}}},'Unknown shared data path')
        ):
            update = dict(op='editComposition',id='main',**changes)
            with self.assertRaisesRegex(ValueError,error):
                next(events([json.dumps(update)], scene=[before]))
        self.assertEqual(before['blocks'],spec['blocks'])
