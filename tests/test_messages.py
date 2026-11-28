import itertools
import unittest

from figures import render
from messages import candidates, code_rows


class DiscreteFigures(unittest.TestCase):
    def test_permutation_round_trip_including_restricted_leads(self):
        for tokens, leads in [('ZYX','ZYX'),('abcd','bd')]:
            orders=[o for o in itertools.permutations(tokens) if o[0] in leads]
            choices=list(map(str,range(len(orders))))
            for i, choice in enumerate(choices):
                rows=code_rows(dict(tokens=list(tokens),leads=list(leads),choices=choices,send=choice,prefix=['F']))
                self.assertEqual(rows[-2]['values'],['F',*orders[i]])
                self.assertEqual(rows[-1]['values'],[choice])

    def test_ring_and_encoder_share_the_same_candidate_order(self):
        ring=dict(values=list('ABCDE'),after='D',skip=['A'],count=2)
        spec=dict(ring=ring,tokens=['M','N'],send='B')
        self.assertEqual(candidates(spec),['E','B'])
        self.assertEqual(code_rows(spec)[-2]['values'],['N','M'])
        with self.assertRaises(ValueError):
            code_rows(dict(spec,send='C'))

    def test_probe_must_belong_to_the_surviving_range(self):
        spec=dict(kind='elimination',title='Find 8',values=[2,5,8],target=8,
                  probes=[dict(at=1,keep='right'),dict(at=0,keep='found')])
        with self.assertRaises(ValueError):
            render(spec)
        spec['probes'][-1]['at']=2
        self.assertIn('match',render(spec))

    def test_scoped_revision_keeps_data_outside_requested_fields(self):
        import json
        from unittest.mock import patch
        from review_edit import edit
        previous={'commands':[dict(op='panel',id='tokens',kind='array',title='Old',values=['A','B'])]}
        report={'model':'mock','passage':'Compare the two tokens.'}
        proposed=json.dumps({'title':'New', 'values':['invented']})
        with patch('review_edit.stream_http',return_value=iter([proposed])):
            edit(previous,['title'],'Change the heading.',report)
        self.assertEqual(report['commands'][0]['values'],['A','B'])
        self.assertEqual(report['commands'][0]['title'],'New')
        self.assertEqual(previous['commands'][0]['title'],'Old')
