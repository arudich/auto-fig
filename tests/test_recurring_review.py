import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import quickjs
import review_studio as rooms
import project_exports
from evaluation.human import capture
from evaluation.feedback.recurrence import flags

ROOT=Path(__file__).resolve().parents[1]


class RecurringReviewTests(unittest.TestCase):
    def test_request_model_and_failure_are_durable_without_manual_export(self):
        with TemporaryDirectory() as folder:
            base=Path(folder)
            with patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(base/'room.sqlite')}),patch.object(capture,'HERE',base/'human'),patch.object(project_exports,'DEST',base/'exports'),patch.object(project_exports.ledger,'publish'):
                rooms.get('graph-diffusion')
                request=dict(room='graph-diffusion',revision='initial',id='attempt-one',kind='request',value='Name the lesson in the title.',model='gpt-6-luna')
                rooms.post('feedback',request)
                project_exports.sync_reviews(request['room'])
                turn=base/'human/reader-rooms/turns/graph-diffusion/attempt-one.json'
                self.assertEqual(json.loads(turn.read_bytes())['model'],'gpt-6-luna')
                self.assertNotIn('state',json.loads(turn.read_bytes())['attempt'])
                args=dict(room=request['room'],id=request['id'],state='failed',detail='Provider returned HTTP 429.')
                rooms.post('draw-outcome',args)
                rooms.post('draw-outcome',dict(args,detail='Late browser disconnect'))
                project_exports.pending()
                saved=json.loads(turn.read_bytes())
                self.assertEqual(saved['attempt']['detail'],args['detail'])
                self.assertEqual(saved['attempt']['state'],'failed')
                self.assertIsNone(saved['imageSha256'])
                self.assertEqual(len(rooms.get(request['room'])['revisions']),2)
                self.assertFalse(list((base/'exports/review').glob('*')))
                rooms.post('feedback',dict(request,id='attempt-two'))
                rooms.post('draw-outcome',dict(args,id='attempt-two',state='no-change',detail='No drawing commands.'))
                project_exports.sync_reviews()
                self.assertEqual(json.loads(turn.with_name('attempt-two.json').read_bytes())['attempt']['state'],'no-change')

    def test_retry_context_includes_only_relevant_requests_once(self):
        ctx=quickjs.Context()
        ctx.eval((ROOT/'web/review-context.js').read_text().replace('export function','function'))
        a=dict(id='initial',text='Explain a method.')
        child=dict(id='other',parent='initial',text='Another branch')
        def event(id,value):return dict(id=id,revision='initial',kind='request',value=value)
        d=dict(revisions=[a,child],feedback=[event('one','Fix the headline.'),event('two','Fix the headline.'),event('other','Go down a different branch'),event('now','Revise as described')])
        result=json.loads(ctx.eval('JSON.stringify(revisionContext('+json.dumps(d)+','+json.dumps([a])+',"now"))'))
        self.assertEqual(result,['Explain a method.','Earlier revision request: Fix the headline.'])

    def test_new_repeat_reopens_a_checked_issue_without_counting_retries_twice(self):
        theme=dict(id='subject',label='State the subject',priority=[],evidence=[])
        for src,unit in [('a','r1'),('retry','r1'),('b','r2')]:
            theme['evidence'].append(dict(source=src,review=unit,quote='Teach the concept in the title.'))
        report,=flags([theme],[dict(source='c',unit='r3',quote='The title still only gives the answer.',suggested=[theme['label']])],
                     [dict(themes=['subject'],reviewedSources=['a','retry','b'])])
        self.assertEqual((report['units'],report['observations'],report['repeatedEntries']),(2,2,1))
        self.assertEqual(report['possible'],['c'])
        self.assertTrue(report['explicit'])

    def test_two_distinct_uncoded_comments_on_one_revision_are_flagged(self):
        theme=dict(id='subject',label='Headline',priority=[],evidence=[])
        notes=[dict(source='a',unit='r1',quote='The title names this example.',suggested=['Headline']),
               dict(source='b',unit='r1',quote='I cannot tell what the headline teaches.',suggested=['Headline'])]
        self.assertEqual(flags([theme],notes,[])[0]['possible'],['a','b'])
        self.assertFalse(flags([theme],[notes[0],dict(notes[0],source='retry')],[]))

    def test_title_check_and_one_click_repair_preserve_body_and_reader_judgments(self):
        with TemporaryDirectory() as folder,patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(folder)/'rooms.db')}):
            original=rooms.get('graph-diffusion')['revisions'][0]
            request='How a Network Exchanges Heat'
            with patch('title_review.review',return_value=dict(verdict='revise',reason='Names the sample result.',replacement=request)) as model:
                self.assertTrue(rooms.check_title('graph-diffusion','initial')['requested'])
                self.assertFalse(rooms.check_title('graph-diffusion','initial')['requested'])
                self.assertEqual(model.call_count,1)
                self.assertEqual(model.call_args.kwargs['model'],'gpt-6.2-sol')
            rooms.retitle('graph-diffusion','initial','corrected')
            result=rooms.get('graph-diffusion')
            new=result['revisions'][-1]
            self.assertEqual(new['parent'],'initial')
            self.assertEqual(new['scene'][0]['headline'],request)
            def body(scene):return [{k:v for k,v in p.items() if k not in ('headline','title')} for p in scene]
            self.assertEqual(body(new['scene']),body(original['scene']))
            self.assertFalse(any(r['kind']=='decision' for r in result['feedback']))
