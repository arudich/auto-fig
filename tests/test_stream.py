"""Protocol regressions that would silently break incremental figure updates."""
import io
import json
import unittest
from unittest.mock import patch

from app import events
from providers import stream_http


class StreamingTests(unittest.TestCase):
    def test_complete_command_is_available_before_next_chunk(self):
        def model():
            yield '{"op":"pan'
            yield 'el","id":"a","kind":"array","title":"a } brace","values":["B"]}'
            self.fail("A complete command should already have been delivered")

        event=next(events(model()))
        self.assertEqual(event["command"]["title"], "a } brace")
        self.assertIn("<svg", event["svg"])

    def test_failed_tail_preserves_earlier_commands(self):
        stream = events(['{"op":"noop"}\n{"op":"'])
        self.assertEqual(next(stream)["command"], {"op": "noop"})
        with self.assertRaises(ValueError):
            next(stream)

    def test_text_outside_a_command_stops_without_reading_more_chunks(self):
        panel = dict(op='panel', id='main', kind='array', title='Trace', values=[1])
        def model():
            yield json.dumps(panel) + '\n stray text'
            self.fail('Waited for more model output after an impossible command prefix.')
        stream = events(model())
        self.assertEqual(next(stream)['command'], panel)
        with self.assertRaisesRegex(ValueError, 'Unexpected text'):
            next(stream)

    def test_noop_and_adjacent_commands(self):
        output = list(events(['{"op":"noop"}{"op":"delete","id":"line"}']))
        self.assertEqual([e["type"] for e in output], ["command", "command", "done"])

    def test_responses_transports_use_the_selected_credentials(self):
        first = {"type":"response.output_text.delta","delta":'{"op":"noop"}'}
        last = {"type":"response.completed"}
        payload = "".join("data: " + json.dumps(e) + "\n\n" for e in (first,last)).encode()
        for provider,key in (("direct","subscription"),("user-key","user"),("managed","app")):
            with self.subTest(provider=provider), patch("providers.auth.token",return_value="subscription"), \
                 patch.dict("os.environ",AUTOFIG_USER_API_KEY="user",AUTOFIG_MANAGED_API_KEY="app"), \
                 patch("providers.post",return_value=io.BytesIO(payload)) as post:
                self.assertEqual(list(stream_http(provider,"a passage")), ['{"op":"noop"}'])
                url,body,credential = post.call_args.args
                self.assertEqual(credential,key)
                self.assertEqual(url,"https://api.openai.com/v1/responses")
                self.assertTrue(body["stream"])
                self.assertFalse(body["store"])

    def test_ollama_stream_and_partial_response(self):
        with patch("providers.post",return_value=io.BytesIO(b'{"message":{"content":"test"},"done":true}\n')):
            self.assertEqual(list(stream_http("ollama","a passage")),["test"])
        with patch("providers.post",return_value=io.BytesIO(b'{}\n')):
            with self.assertRaisesRegex(ValueError,"disconnected"):
                list(stream_http("ollama","a passage"))

class RepetitiveStreams(unittest.TestCase):
    def test_repeated_no_change_tail_stops_without_consuming_more_chunks(self):
        noop = json.dumps(dict(op='noop'))
        panel = dict(op='panel', kind='array', id='trace', title='Trace', values=['1'])
        def stream():
            yield json.dumps(panel)
            yield noop * 3
            self.fail('Consumed the rest of a stuck stream')
        it = events(stream())
        self.assertEqual(next(it)['command'], panel)
        self.assertEqual(next(it)['command']['op'], 'noop')
        self.assertEqual(next(it)['command']['op'], 'noop')
        with self.assertRaisesRegex(ValueError, 'repeating'):
            next(it)
        result = list(events([noop, json.dumps(panel), noop, noop]))
        self.assertEqual(result[-1]['type'], 'done')


class PresentationEdits(unittest.TestCase):
    def test_chained_figure_wide_edits_use_current_colors(self):
        panels=[dict(op='panel',id=i,kind='array',title='Find X',values=['A','X'],highlight=[1]) for i in ['a','b']]
        edits=[dict(op='restyle',id='*',**{'from':'brown','to':'blue'}),
               dict(op='restyle',id='*',**{'from':'blue','pattern':'dots'}),
               dict(op='caption',id='a',field='title',text='Find A')]
        out=[e['command'] for e in events(map(json.dumps,edits),scene=panels) if e['type']=='command']
        for p in out[2:4]:
            self.assertEqual(p['appearance']['orange'],{'tone':'blue','pattern':'dots'})
            self.assertEqual(p['appearance']['blue'],p['appearance']['orange'])
            self.assertEqual(p['values'],['A','X'])
        self.assertEqual(out[-1]['title'],'Find A')
        self.assertEqual(out[-1]['id'],'a')
        self.assertEqual(out[-1]['appearance'],out[2]['appearance'])
        self.assertNotIn('appearance',panels[0])

    def test_simple_recolor_requires_a_figure_and_entire_request(self):
        from presentation import quick_recolor
        scene=[{'op':'panel'}]
        phrase='Change all brown highlighting to blue highlighting.'
        self.assertEqual(quick_recolor(phrase,scene)['to'],'blue')
        self.assertIsNone(quick_recolor(phrase,[]))
        self.assertIsNone(quick_recolor(phrase+' Also change the title.',scene))

    def test_first_routing_headline_uses_counts_and_caption_edits_still_work(self):
        panel=dict(op='panel',id='route',kind='cohort',headline='rises '*30,title='Follow the jobs',
                   population='Incoming jobs',selection='Second pool',destinations=['First','Second'],
                   groups=[dict(label='Short',total=80,selected=8),dict(label='Long',total=40,selected=16)],
                   focus='Short')
        first=next(events([json.dumps(panel)]))['command']
        self.assertEqual(first['headline'],'Incoming jobs · Short: 66.7% → 33.3%')
        edit=dict(op='caption',id='route',field='headline',text='Queues on Two Workers')
        custom=next(events([json.dumps(edit)],scene=[first]))['command']
        self.assertEqual(next(events([json.dumps(custom)],scene=[custom]))['command']['headline'],edit['text'])
        none=dict(panel,groups=[dict(g,selected=0) for g in panel['groups']])
        self.assertIn('empty selection',next(events([json.dumps(none)]))['command']['headline'])

    def test_sampling_headline_uses_the_outcome_shown_in_the_first_panel(self):
        panel=dict(op='panel',id='sample',kind='partition',headline='Draw selects Retry',title='Follow the draw',
                   bins=[dict(label=k,weight=w) for k,w in zip(['Batch','Interactive','Retry','Maintenance'],
                                                                   [46,3,2,49])],draw=.48)
        first=next(events([json.dumps(panel)]))['command']
        self.assertEqual(first['headline'],'Inverse Transform Sampling · 0.48 → Interactive')
        at_cut=next(events([json.dumps(dict(first,draw=.49))],scene=[first]))['command']
        self.assertEqual(at_cut['headline'],'Inverse Transform Sampling · 0.49 → Retry')


class OverloadTests(unittest.TestCase):
    def test_a_brief_overload_gets_one_more_request(self):
        # retry-3, pareto head-h: HTTP 503 before any text, and the redraw was lost.
        import urllib.error
        import providers
        busy = lambda code: urllib.error.HTTPError('https://example.invalid', code, 'Service Unavailable', {}, io.BytesIO())
        with patch.object(providers, 'OVERLOAD_WAIT', 0), patch('urllib.request.urlopen', side_effect=[busy(503), 'the stream']) as opened:
            self.assertEqual(providers.post('https://example.invalid', {}), 'the stream')
            self.assertEqual(opened.call_count, 2)
        # A second overload, or an error that a repeat cannot help, goes to the caller.
        with patch.object(providers, 'OVERLOAD_WAIT', 0), patch('urllib.request.urlopen', side_effect=[busy(503), busy(503)]):
            self.assertRaises(urllib.error.HTTPError, providers.post, 'https://example.invalid', {})
        with patch('urllib.request.urlopen', side_effect=[busy(401), 'unused']) as opened:
            self.assertRaises(urllib.error.HTTPError, providers.post, 'https://example.invalid', {})
            self.assertEqual(opened.call_count, 1)
