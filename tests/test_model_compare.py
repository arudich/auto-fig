import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import app
import harness
import model_compare
import review_studio as rooms

PANEL = {"op": "panel", "id": "active", "kind": "array", "title": "Only links with a nonempty row advance",
         "values": ["L2", "L5", "L6"], "highlight": [0, 1, 2]}


class ModelComparisonChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        tmp = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {'AUTOFIG_REVIEW_DB': str(tmp / 'room.sqlite')})
        self.store = patch.object(model_compare, 'STORE', tmp / 'store')
        self.env.start(); self.store.start()
        rooms.get('graph-diffusion')
        rooms.post('feedback', dict(room='graph-diffusion', id='d1', revision='initial', kind='decision', value='slide-ready'))

    def tearDown(self):
        self.store.stop(); self.env.stop(); self.tmp.cleanup()

    def fake(self, chunks, sent):
        def transport(*args, **kwargs):
            prompt, on_usage = args[-2:]
            sent.append((prompt, kwargs.get('instructions') or kwargs.get('instructions_override')))
            yield from chunks
            on_usage({'input_tokens': 10, 'output_tokens': 20})
        return transport

    def run_arm(self, arm, chunks, sent):
        name = 'stream_http' if arm == 'sol' else 'stream_anthropic'
        with patch.object(model_compare, name, self.fake(chunks, sent)):
            return list(model_compare.draw(arm, 'graph-diffusion', 'initial', app.events))

    def test_both_drawers_receive_the_identical_first_draw_request(self):
        sent = []
        body = json.dumps(PANEL)
        sol = self.run_arm('sol', [body[:30], body[30:]], sent)
        claude = self.run_arm('claude', ['```json\n', body[:50], body[50:], '\n``', '`\n'], sent)
        self.assertEqual(sent[0], sent[1])
        prompt, instructions = sent[0]
        self.assertEqual(json.loads(prompt)['drawing_mode'], 'compact')
        self.assertEqual(json.loads(prompt)['originalObjective'], json.loads(prompt)['text'])
        self.assertEqual(instructions, harness.for_turn(prompt))
        for events in (sol, claude):
            self.assertEqual([e['type'] for e in events], ['modelText', 'command', 'done', 'saved'])
            self.assertIn('<svg', events[1]['svg'])
        saved = model_compare.runs('graph-diffusion', 'initial')
        self.assertEqual([r['arm'] for r in saved], ['sol', 'claude'])
        self.assertEqual({r['state'] for r in saved}, {'finished'})
        self.assertTrue(saved[1]['fencesStripped'])
        self.assertIsNone(saved[0]['fencesStripped'])
        listed = model_compare.approved()
        self.assertEqual(listed[0]['runs']['claude']['id'], saved[1]['id'])

    def test_failed_stream_keeps_completed_panels_and_the_raw_output(self):
        def broken(prompt, on_usage=None, **kwargs):
            yield json.dumps(PANEL)
            raise ValueError('Claude declined the request.')
        with patch.object(model_compare, 'stream_anthropic', broken):
            events = list(model_compare.draw('claude', 'graph-diffusion', 'initial', app.events))
        self.assertEqual([e['type'] for e in events], ['modelText', 'command', 'error', 'saved'])
        run = model_compare.runs('graph-diffusion', 'initial')[-1]
        self.assertEqual((run['state'], run['error'], len(run['commands'])), ('failed', 'Claude declined the request.', 1))

    def test_replay_renders_a_saved_output_as_a_separate_labeled_attempt(self):
        def rejected_then(prompt, on_usage=None, **kwargs):
            yield json.dumps(dict(PANEL, values='not a list'))
        with patch.object(model_compare, 'stream_anthropic', rejected_then):
            list(model_compare.draw('claude', 'graph-diffusion', 'initial', app.events))
        live = model_compare.runs('graph-diffusion', 'initial')[0]
        self.assertEqual(len(live['rejected']), 1)
        record = model_compare._folder('graph-diffusion', 'initial') / (live['id'] + '.json')
        saved = json.loads(record.read_text())
        record.write_text(json.dumps(dict(saved, rawOutput=json.dumps(PANEL))))
        replay = model_compare.replay('graph-diffusion', 'initial', live['id'], app.events)
        self.assertEqual((replay['replayOf'], len(replay['commands']), replay['rejected']), (live['id'], 1, []))
        self.assertEqual([r['id'] for r in model_compare.runs('graph-diffusion', 'initial')], [live['id'], replay['id']])
        with self.assertRaises(ValueError):
            model_compare.replay('graph-diffusion', 'initial', replay['id'], app.events)

    def test_retry_sends_review_studios_layout_guidance_and_diagnostics(self):
        bad = dict(PANEL, values='not a list')
        sent = []
        for arm in ('sol', 'claude'):
            self.run_arm(arm, [json.dumps(bad)], sent)
        first = {r['arm']: r for r in model_compare.runs('graph-diffusion', 'initial')}
        issue = {'command': dict(PANEL, id='other', kind='vector'), 'message': 'Label layout: “x” runs outside the panel.'}
        for arm in ('sol', 'claude'):
            name = 'stream_http' if arm == 'sol' else 'stream_anthropic'
            with patch.object(model_compare, name, self.fake([json.dumps(PANEL)], sent)):
                list(model_compare.draw(arm, 'graph-diffusion', 'initial', app.events,
                                        retry_of=first[arm]['id'], layout_issues=[issue]))
        sol_retry, claude_retry = (json.loads(prompt) for prompt, _ in sent[2:])
        self.assertEqual(sol_retry, claude_retry)
        expected = model_compare.retry_recent(
            json.loads((model_compare._folder('graph-diffusion', 'initial') / (first['sol']['id'] + '.json')).read_text()), [issue])
        self.assertEqual(sol_retry['recent'], expected)
        self.assertEqual(expected[0], model_compare.LAYOUT_GUIDANCE)
        text = '\n'.join(expected)
        self.assertIn('active (array): ', text)
        self.assertIn('other (vector): Label layout:', text)
        self.assertIn('Rejected panel source: {"op":"panel","id":"active"', text)
        self.assertEqual(sol_retry['text'], sol_retry['originalObjective'])
        retry = model_compare.runs('graph-diffusion', 'initial')[-1]
        self.assertEqual((retry['retryOf'], retry['state'], len(retry['commands'])), (first['claude']['id'], 'finished', 1))
        with self.assertRaisesRegex(ValueError, 'nothing to retry'):
            model_compare.draw('claude', 'graph-diffusion', 'initial', app.events, retry_of=retry['id'])
        with self.assertRaisesRegex(ValueError, 'same drawer'):
            model_compare.draw('sol', 'graph-diffusion', 'initial', app.events, retry_of=retry['id'])

    def test_only_currently_approved_revisions_can_be_drawn_or_judged(self):
        rooms.post('feedback', dict(room='graph-diffusion', id='d2', revision='initial', kind='decision', value='revise'))
        self.assertEqual(model_compare.approved(), [])
        with self.assertRaises(ValueError):
            model_compare.draw('sol', 'graph-diffusion', 'initial', app.events)
        with self.assertRaises(ValueError):
            model_compare.judge('graph-diffusion', 'initial', 'sol', '', {})

    def test_strip_fences_passes_plain_json_unchanged(self):
        note = {}
        text = '{"a":1}\n{"b":"`x`"}'
        self.assertEqual(''.join(model_compare.strip_fences(iter([text[:9], text[9:]]), note)), text)
        self.assertEqual(note, {})


if __name__ == '__main__':
    unittest.main()
