import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import Request, urlopen

from app import Handler
from review_studio import database, post


class ComparisonTransport(unittest.TestCase):
    def test_studio_stream_recovers_a_good_panel_and_records_first_draw_failures(self):
        approved=dict(op='panel',id='p',kind='array',title='Valid Values',values=[1,2])

        def stream(provider,prompt,usage,**options):
            yield '{"op":"panel","id":"p","kind":"array","values":[NaN]}'
            yield '{"id":"unusable"}'
            yield json.dumps(approved)
            usage({'output_tokens':40})

        with TemporaryDirectory() as folder,patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(folder)/'reviews.sqlite')}):
            with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server,patch('app.stream_http',side_effect=stream):
                threading.Thread(target=server.serve_forever,daemon=True).start()
                origin=f'http://127.0.0.1:{server.server_port}'
                payload=dict(provider='direct',model='gpt-6.2-sol',studio=True,session='first',
                             reviewRoom='first',text='Draw the values.',scene=[],recent=[])
                request=Request(origin+'/api/turn',json.dumps(payload).encode(),
                                headers={'Origin':origin,'Content-Type':'application/json'})
                try:
                    with urlopen(request) as response:
                        result=[json.loads(line) for line in response]
                finally:
                    server.shutdown()
            self.assertEqual([event['type'] for event in result],['modelText','rejected','rejected','command','done'])
            self.assertEqual(result[1]['command'],dict(op='panel',id='p',kind='array'))
            self.assertEqual(result[3]['command'],approved)
            post('draw-outcome',dict(room='first',id='first',first=True,state='failed',
                                     detail='The browser could not show this figure.',layoutContext='Check the label.'))
            with database() as db:
                attempt=db.execute('SELECT * FROM studio_draws').fetchone()
                self.assertEqual(attempt['prompt'],payload['text'])
                self.assertEqual(json.loads(attempt['stream'])['usage'],{'output_tokens':40})
                self.assertEqual(json.loads(attempt['result'])['state'],'failed')
                self.assertFalse(db.execute("SELECT 1 FROM rooms WHERE id='first'").fetchone())

    def test_review_turns_default_to_compact_for_the_first_draw_and_revisions(self):
        panel = dict(op='panel', kind='vector', id='main', height=220,
                     headline='Trace the Sample', program="fig.text(500,110,'Sample')")
        objective = 'Show the sample before and after an update.'
        inputs = []

        def stream(provider, prompt, usage, **options):
            inputs.append(json.loads(prompt))
            yield json.dumps(panel)

        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server, patch('app.stream_http',side_effect=stream):
            threading.Thread(target=server.serve_forever,daemon=True).start()
            origin = f'http://127.0.0.1:{server.server_port}'
            try:
                for scene, text in [([],objective),([panel],'Change the sample label.')]:
                    payload = dict(provider='direct',session='review',reviewRoom='fixture',
                                   text=text,scene=scene,recent=[],originalObjective=objective,capture=True)
                    request = Request(origin+'/api/turn',json.dumps(payload).encode(),
                                      headers={'Origin':origin,'Content-Type':'application/json'})
                    with urlopen(request) as response:
                        events = [json.loads(line) for line in response]
                    contract = events[0]['instructions']
                    self.assertEqual(inputs[-1]['drawing_mode'],'compact')
                    self.assertEqual(inputs[-1]['originalObjective'],objective)
                    self.assertIn('fig.box',contract)
                    self.assertNotIn('"kind":"composition"',contract)
                    self.assertNotIn('fig.heatmap',contract)
                    self.assertEqual('editVector' in contract,bool(scene))
                    event_types = [event['type'] for event in events]
                    self.assertIn('done',event_types)
                    self.assertNotIn('error',event_types)
            finally:
                server.shutdown()

    def test_composition_edits_reach_the_same_figure_through_the_live_endpoint(self):
        spec = dict(op='panel',kind='composition',id='main',headline='Watch the Sample Change',
                    rows=[{'columns':['matrix','result'],'widths':[2,1]}],
                    data={'sample':4},roles={'observed':['blue','Observed']},blocks={
                        'matrix':dict(kind='matrix',values=[[[{'$ref':'sample'},'@observed']]]),
                        'result':dict(kind='steps',style='results',
                                      items=[['Reading',{'$ref':'sample'},'@observed']])})
        edit = dict(op='editComposition',id='main',set={'data':{'sample':6},'roles':{'observed':'purple'}})

        def stream(provider, prompt, usage, *, model):
            context = json.loads(prompt)
            if context['scene']:
                self.assertEqual(context['scene'][0]['layoutSummary'][0]['blocks'][1]['id'], 'result')
                yield json.dumps(edit)
            else:
                self.assertEqual(context['drawing_contract'], 'composition')
                raw = json.dumps(spec)
                yield raw[:47]
                yield raw[47:]

        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server, patch('app.stream_http',side_effect=stream):
            threading.Thread(target=server.serve_forever,daemon=True).start()
            origin = f'http://127.0.0.1:{server.server_port}'
            def draw(text, scene):
                payload = dict(provider='direct',session='compose',text=text,scene=scene,recent=[],
                               model='gpt-6.2-sol',capture=True)
                request = Request(origin+'/api/turn',json.dumps(payload).encode(),
                                  headers={'Origin':origin,'Content-Type':'application/json'})
                with urlopen(request) as response:
                    results = [json.loads(line) for line in response]
                self.assertFalse(any(event['type']=='error' for event in results))
                return next(event for event in results if event['type']=='command' and event['command']['op']=='panel')

            try:
                first = draw('Show the sampled value. Use the composition API.', [])
                second = draw('Increase the measured value to six.', [first['command']])
                self.assertEqual(first['command']['layoutSummary'], second['command']['layoutSummary'])
                self.assertEqual(second['command']['data']['sample'], 6)
                self.assertEqual(second['command']['roles']['observed'], ['purple','Observed'])
                self.assertEqual(second['svg'].count('>6</'), 2)
            finally:
                server.shutdown()

    def test_model_and_capture_are_per_request(self):
        def stream(provider,prompt,usage,*,model):
            yield json.dumps({'op':'panel','id':'p','kind':'array','title':model,'values':['A']})
            usage({'output_tokens':15})

        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server, patch('app.stream_http',side_effect=stream) as transport:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            origin='http://127.0.0.1:'+str(server.server_port)
            try:
                for name in ['gpt-6-luna','gpt-6-sol']:
                    payload=dict(provider='direct',session='branch',text='Test',scene=[],recent=[name],model=name,capture=True)
                    request=Request(origin+'/api/turn',json.dumps(payload).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
                    with urlopen(request) as res:
                        events=[json.loads(line) for line in res]
                    self.assertEqual(events[0]['model'],name)
                    self.assertEqual(json.loads(events[0]['prompt'])['recent'],[name])
                    self.assertEqual(events[-1]['usage']['output_tokens'],15)
                    self.assertEqual(json.loads(events[-1]['output'])['title'],name)
                self.assertEqual(transport.call_count,2)
            finally:
                server.shutdown()


class ClaudeStudioDrawer(unittest.TestCase):
    def test_studio_draws_with_claude_on_the_same_request_and_reports_both_drawers(self):
        import harness
        approved=dict(op='panel',id='p',kind='array',title='Valid Values',values=[1,2])
        seen={}

        def stream(prompt,usage,**options):
            seen.update(options,prompt=prompt)
            yield '```json\n'+json.dumps(approved)+'\n```'
            usage({'output_tokens':40})

        def post_turn(origin,**changes):
            payload=dict(provider='anthropic',model='claude-opus-5-5',studio=True,session='first',
                         reviewRoom='first',text='Draw the values.',scene=[],recent=[])
            payload.update(changes)
            return Request(origin+'/api/turn',json.dumps(payload).encode(),
                           headers={'Origin':origin,'Content-Type':'application/json'})

        with TemporaryDirectory() as folder,patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(folder)/'reviews.sqlite')}):
            with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server,patch('app.stream_anthropic',side_effect=stream), \
                    patch('app.claude_auth.status',return_value={'connected':True}):
                threading.Thread(target=server.serve_forever,daemon=True).start()
                origin=f'http://127.0.0.1:{server.server_port}'
                try:
                    with urlopen(post_turn(origin)) as response:
                        result=[json.loads(line) for line in response]
                    with self.assertRaises(Exception) as mismatch:
                        urlopen(post_turn(origin,model='gpt-6.2-sol'))
                    with patch('app.auth.status',return_value={'email':'reader@example.test'}), \
                            urlopen(Request(origin+'/api/status',headers={'Origin':origin})) as response:
                        status=json.loads(response.read())
                    with patch('app.auth.status',return_value=None), \
                            urlopen(Request(origin+'/api/status',headers={'Origin':origin})) as response:
                        without_sol=json.loads(response.read())
                finally:
                    server.shutdown()
            self.assertEqual(result[-2]['command'],approved)
            self.assertEqual(mismatch.exception.code,400)
            # Claude receives the instructions and input that Sol would receive for this turn.
            self.assertEqual(seen['instructions'],harness.for_turn(seen['prompt']))
            self.assertEqual((seen['model'],seen['effort'],seen['time_limit']),('claude-opus-5-5','medium',180))
            self.assertEqual([d['provider'] for d in status['drawers']],['anthropic','direct'])
            # Sol is the reader's default drawer. Claude draws by default only while Sol is not connected.
            self.assertEqual((status['defaultDrawer'],without_sol['defaultDrawer']),('gpt-6.2-sol','claude-opus-5-5'))
            with database() as db:
                attempt=db.execute('SELECT * FROM studio_draws').fetchone()
                self.assertEqual(json.loads(attempt['stream'])['usage'],{'output_tokens':40})
