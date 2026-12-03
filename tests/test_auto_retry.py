"""A review-room draw gets one automatic redraw when the machine check finds a defect.

The reader: "if we detect defects that aren't strong enough to fail outright, we should still report
them back and let the model adjust it". The first figure stays unless the redraw is better by the check.
"""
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
import harness
import layout_audit
from review_studio import database

CARD = "fig.rect({x:20,y:20,width:300,height:200,stroke:colors.neutral.ink,fill:'none'});"
CLEAN = dict(op='panel', id='main', kind='vector', height=260, headline='Split One Point',
             program=CARD + "fig.text(40,60,'P: 33% Blue',18,colors.blue,'start','bold');")
BROKEN = dict(CLEAN, program=CARD + "fig.text(40,60,'P: NaN% Blue',18,colors.blue,'start','bold');")
LONG = dict(CLEAN, headline='A Headline That Runs Far Past the Fifty Characters One Line Holds')
UNREADABLE = dict(CLEAN, program="fig.text(40,60,'$\\\\frac{1$',18);")


def turn(answers, **more):
    """Send one review-room draw. ANSWERS are the model's outputs, one for each call."""
    prompts = []

    def stream(provider, prompt, usage, **options):
        prompts.append(json.loads(prompt))
        answer = answers[len(prompts) - 1]
        if isinstance(answer, Exception):
            raise answer
        yield answer if isinstance(answer, str) else json.dumps(answer)
        usage({'output_tokens': 40 * len(prompts)})

    with TemporaryDirectory() as folder, patch.dict(os.environ, {'AUTOFIG_REVIEW_DB': str(Path(folder) / 'reviews.sqlite')}):
        with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server, patch('app.stream_http', side_effect=stream):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            origin = f'http://127.0.0.1:{server.server_port}'
            payload = dict(provider='direct', model='gpt-6.2-sol', studio=True, session='first', reviewRoom='first',
                           text='Show how one point is split.', scene=[], recent=[], **more)
            request = Request(origin + '/api/turn', json.dumps(payload).encode(),
                              headers={'Origin': origin, 'Content-Type': 'application/json'})
            try:
                with urlopen(request) as response:
                    result = [json.loads(line) for line in response]
            finally:
                server.shutdown()
        with database() as db:
            saved = json.loads(db.execute('SELECT stream FROM studio_draws').fetchone()['stream'])
    return result, prompts, saved


class AutoRetryTests(unittest.TestCase):
    def test_a_hard_defect_is_reported_with_the_figure_and_the_better_redraw_replaces_it(self):
        result, prompts, saved = turn([BROKEN, CLEAN])
        self.assertEqual([(e['type'], e.get('state')) for e in result],
                         [('modelText', None), ('command', None), ('retry', 'started'), ('modelText', None),
                          ('command', None), ('retry', 'finished'), ('done', None)])
        self.assertIn('NaN', result[1]['command']['program'])   # The first figure shows at the usual time.
        self.assertTrue(result[4]['redraw'])
        self.assertNotIn('NaN', result[4]['command']['program'])
        self.assertEqual((result[5]['kept'], result[5]['before'], result[5]['after']),
                         ('retry', dict(hard=1, soft=0), dict(hard=0, soft=0)))
        second = prompts[1]
        self.assertEqual(second['text'], layout_audit.RETRY_REQUEST)
        self.assertEqual(second['originalObjective'], 'Show how one point is split.')
        self.assertIn('"P: NaN% Blue" shows a value that the program did not compute', second['recent'][0])
        self.assertEqual(second['scene'][0]['program'], BROKEN['program'])
        # Both attempts and the outcome stay with the draw's record.
        self.assertEqual([e['type'] for e in saved['events']], ['command', 'retry', 'command', 'retry'])
        self.assertEqual(saved['events'][3]['usage'], {'output_tokens': 80})
        self.assertEqual(saved['usage'], {'output_tokens': 40})

    def test_a_softer_defect_alone_causes_the_redraw(self):
        result, prompts, _ = turn([LONG, CLEAN])
        self.assertEqual(result[2]['soft'], ['The headline has 65 characters. One line holds 50. Make it shorter.'])
        self.assertEqual((result[2]['hard'], result[-2]['kept']), ([], 'retry'))
        self.assertEqual(result[-3]['command']['headline'], 'Split One Point')

    def test_a_redraw_can_be_an_edit_that_sets_only_the_headline(self):
        result, prompts, _ = turn([LONG, dict(op='editVector', id='main', headline='Split One Point')])
        self.assertIn('"headline":"New Headline"', harness.for_turn(json.dumps(prompts[1])))   # What the redraw was offered.
        redrawn = result[-3]
        self.assertEqual((redrawn['type'], redrawn['redraw'], redrawn['command']['op']), ('command', True, 'panel'))
        self.assertEqual((redrawn['command']['headline'], redrawn['command']['program']), ('Split One Point', LONG['program']))
        self.assertEqual((result[-2]['kept'], result[-2]['after']), ('retry', dict(hard=0, soft=0)))

    def test_the_first_figure_stays_when_the_redraw_is_no_better_fails_or_is_rejected(self):
        for second, reason in ((BROKEN, 'not better by the machine check'), (RuntimeError('Provider stopped.'), 'Provider stopped.'),
                               (UNREADABLE, 'ParseSyntaxException'), ('not a command', 'Expected a JSON drawing command.')):
            result, prompts, _ = turn([BROKEN, second])
            self.assertEqual(len(prompts), 2)
            self.assertEqual([e['type'] for e in result if e['type'] in ('command', 'error', 'done')], ['command', 'done'], reason)
            self.assertEqual(result[-2]['kept'], 'first')
            self.assertIn(reason, result[-2]['reason'])

    def test_a_clean_figure_and_an_opted_out_turn_draw_once(self):
        result, prompts, _ = turn([CLEAN])
        self.assertEqual(([e['type'] for e in result], len(prompts)), (['modelText', 'command', 'done'], 1))
        result, prompts, _ = turn([BROKEN], autoRetry=False)
        self.assertEqual(([e['type'] for e in result], len(prompts)), (['modelText', 'command', 'done'], 1))

    def test_a_rejected_first_draw_is_redrawn_from_its_rejection(self):
        result, prompts, _ = turn([UNREADABLE, CLEAN])
        self.assertEqual([e['type'] for e in result], ['modelText', 'rejected', 'retry', 'modelText', 'command', 'retry', 'done'])
        self.assertIn('The renderer could not draw the program, so there is no figure. Reason:', prompts[1]['recent'][0])
        self.assertTrue(prompts[1]['recent'][1].startswith('The rejected command: {'))
        self.assertEqual((result[-2]['kept'], result[-2]['before'], result[-2]['after']), ('retry', None, dict(hard=0, soft=0)))

    def test_a_slow_first_draw_gets_no_redraw(self):
        with patch('app.RETRY_START_LIMIT', -1):
            result, prompts, _ = turn([BROKEN])
        self.assertEqual(([(e['type'], e.get('state')) for e in result][2], len(prompts)), (('retry', 'skipped'), 1))


if __name__ == '__main__':
    unittest.main()
