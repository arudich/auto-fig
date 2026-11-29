import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import review_studio
from curvature_view import trace_with_coefficients
from evaluation.human import capture
from evaluation.data_reporting import case_for_room, drawer_context, load_case
from figures import render
from refinement_studies import catalog


class RefinementTests(unittest.TestCase):
    def test_data_chain_keeps_the_pinned_case_for_reader_revisions(self):
        chain=next(c for c in catalog() if c.get('protocol')=='data-review' and c['topic']=='kmeans-3d-trajectory')
        room=chain['room']
        case_id=case_for_room(room)
        spec,dataset,digest=load_case(case_id)
        with TemporaryDirectory() as tmp, patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(tmp)/'reviews.db')}):
            room_data=review_studio.get(room,export=True)
            self.assertEqual(room_data['dataCase']['datasetSha256'],digest)
            self.assertEqual(room_data['originalObjective'],spec['prompt'])
            self.assertTrue(room_data['automatedChain']['stages'][0]['critique']['instruction'])
            draft=room_data['revisions'][-1]
            self.assertEqual(draft['parent'],'initial')
            context=json.loads(drawer_context(spec,dataset,[],draft['scene'],'Clarify the arrows',spec['prompt']))
            self.assertEqual(context['dataset'],dataset)
            self.assertEqual(context['drawing_mode'],'compact')
            self.assertNotIn('dataset',context['scene'][0]['data'])
            self.assertEqual(room_data['feedback'],[])

    def test_coefficient_view_uses_computed_weights_and_supported_text(self):
        _,alpha,beta=trace_with_coefficients({})
        self.assertEqual(alpha.tolist(),[-1.8,-3.0])
        self.assertAlmostEqual(beta[0],-1.44)
        self.assertAlmostEqual(beta[1],1.44)
        svg=render(dict(op='panel',kind='curvature',id='p',title='Steps',showCoefficients=True))
        self.assertIn('Δx · q',svg)
        self.assertNotIn(r'\alpha',svg)

    def test_shared_draft_can_receive_independent_human_feedback_and_followups(self):
        arms=[c for c in catalog() if c['topic']=='lbfgs' and c['drawer']=='luna']
        self.assertEqual(len({c['stages'][0]['sha'] for c in arms}),1)
        chain=next(c for c in arms if c.get('protocol')=='verified')
        room=chain['room'];first=chain['stages'][0]['id'];end=chain['stages'][-1]['id']
        with TemporaryDirectory() as tmp, patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(tmp)/'reviews.db')}):
            review_studio.get(room)
            base=dict(room=room,revision=first,kind='critic-helpfulness',value='useful',id='my-critic-vote')
            review_studio.post('feedback',base)
            with self.assertRaises(ValueError):
                review_studio.post('feedback',dict(base,kind='chain-outcome',value='better',id='wrong-stage'))
            review_studio.post('feedback',dict(base,revision=end,kind='chain-outcome',value='similar',id='my-outcome'))
            current=next(r for r in review_studio.get(room,export=True)['revisions'] if r['id']==end)
            revision=dict(room=room,id='human-branch',parent=end,text='Make the arrows clearer',model=current['model'],
                          scene=current['scene'],png=current['png'])
            review_studio.post('feedback',dict(base,revision=end,kind='request',value=revision['text'],id=revision['id']))
            review_studio.post('revision',revision)
            exported=review_studio.get(room,export=True)
            with patch.object(capture,'HERE',Path(tmp)/'human'):
                capture.import_reader_room(exported)
                archived=json.loads((capture.HERE/'reader-rooms'/(room+'.json')).read_text())
                self.assertEqual(archived['revisions'][-1]['parent'],end)
                self.assertEqual(archived['automatedChain']['agentAssessment'],chain['agentAssessment'])
                self.assertEqual([e['kind'] for e in archived['feedback']],['critic-helpfulness','chain-outcome','request'])
            other=review_studio.get(next(c['room'] for c in arms if c['critic']=='terra'))
            self.assertEqual(other['feedback'],[])
