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
                self.assertNotIn(attempt['context'], instructions())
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
