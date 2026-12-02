import unittest

from figures import DRAW
from harness import instructions, lookup


class HarnessTests(unittest.TestCase):
    def test_revision_question_survives_eviction_from_recent_transcript(self):
        import json
        from harness import input_context
        ctx=json.loads(input_context(['Recent feedback only'],[{'id':'main'}],'Use equal weights','Show both time scales'))
        self.assertEqual(ctx['originalObjective'],'Show both time scales')
        self.assertEqual(ctx['text'],'Use equal weights')

    def test_catalog_covers_renderer(self):
        self.assertEqual(set(lookup()['capabilities']), set(DRAW))

    def test_review_history_stays_out_of_drawer_context(self):
        records = lookup('subtitle')['memory']
        self.assertTrue(records)
        for record in records:
            for attempt in record['attempts']:
                self.assertNotIn(attempt['change'], instructions())
        self.assertEqual(lookup('unmatched-term-482')['memory'], [])

    def test_operation_lookup_uses_no_example_ids(self):
        from harness import input_context, for_turn
        prompt=input_context([], [], 'Find the points in the selection window on this microscopy slide.')
        self.assertIn('spatial-first',prompt)
        self.assertNotIn('\ngeometry:',for_turn(prompt))
        self.assertNotIn('spatial-first',input_context([], [], 'Plot the experimental points against temperature.'))
        self.assertNotIn('spatial-first',input_context([], [{'id':'p'}], 'Change the points in the selection window.'))

    def test_matched_layout_is_retrieved_for_explicit_first_turn_comparisons(self):
        from harness import MATCHED_VIEW_GUIDE, for_turn, input_context
        for text in ('Show the two frames side by side.', 'Compare the two runs on the same scale.'):
            prompt=input_context([],[],text)
            self.assertEqual(for_turn(prompt),instructions()+'\n\n'+MATCHED_VIEW_GUIDE)
        self.assertNotIn(MATCHED_VIEW_GUIDE,for_turn(input_context([],[],'Draw two points.')))
        self.assertNotIn(MATCHED_VIEW_GUIDE,for_turn(input_context([],[{'id':'p'}],'Put them side by side.')))

    def test_every_production_route_keeps_the_shared_editorial_brief_and_custom_drawing(self):
        import json
        from harness import ROOT, ROUTE_KINDS, for_turn
        brief = (ROOT / 'drawing.md').read_text()
        for route in [None, *ROUTE_KINDS]:
            with self.subTest(route=route):
                contract = for_turn(json.dumps({'drawing_contract': route}))
                self.assertIn(brief, contract)
                self.assertIn('\nvector:', contract)
                for kind in ROUTE_KINDS.get(route, ()):
                    self.assertIn('\n' + kind + ':', contract)

    def test_plotting_standards_reach_full_compact_and_typed_draws_and_edits(self):
        import json
        from harness import ROOT, ROUTE_KINDS, for_turn

        standards = (ROOT / 'drawing-standards.md').read_text().strip()
        contexts = [{'drawing_contract': route} for route in (None, *ROUTE_KINDS, 'frames', 'composition')]
        contexts.extend({'scene': [{'kind': kind}]} for kind in ('vector', 'composition', 'frames'))
        contexts.extend([
            {'drawing_mode': 'compact'},
            {'drawing_mode': 'compact', 'dataset': {}},
            {'drawing_mode': 'compact', 'scene': [{'kind': 'composition'}]},
        ])
        self.assertEqual(instructions().count(standards), 1)
        for context in contexts:
            with self.subTest(context=context):
                self.assertEqual(for_turn(json.dumps(context)).count(standards), 1)


class ReviewRoomContract(unittest.TestCase):
    def test_new_figures_use_the_core_and_block_figures_keep_their_contract(self):
        import harness
        first=harness.for_turn(harness.input_context([],[],'Explain a heap.','Explain a heap.',compact=True))
        self.assertIn('fig.link',first)
        self.assertIn('Attach every sentence to what it explains',first)
        self.assertNotIn('rows lists block IDs',first)
        self.assertLess(len(first),len(harness.composition_instructions())/2)
        vector=[dict(op='panel',id='main',kind='vector',height=200,program="fig.text(10,10,'a')")]
        self.assertIn('fig.link',harness.for_turn(harness.input_context([],vector,'Make it bold.','Explain a heap.',compact=True)))
        blocks=[dict(op='panel',id='main',kind='composition',rows=[['a']],blocks={'a':dict(kind='steps',items=[['x',1]])})]
        revised=harness.for_turn(harness.input_context([],blocks,'Shorten it.','Explain a heap.',compact=True))
        self.assertIn('rows lists block IDs',revised)
        self.assertNotIn('fig.link',revised)

    def test_a_dataset_turn_adds_the_chart_helpers_its_guides_name(self):
        import harness
        self.assertIn('fig.heatmap(rect',harness.core_instructions(True))
        self.assertIn('fig.mirrorBars(rect',harness.core_instructions(True))
        self.assertNotIn('fig.heatmap',harness.core_instructions())
