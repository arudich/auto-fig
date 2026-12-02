import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import library_ablation


class LibraryAblationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Path(folder.name)
        runs = self.store / 'pilot' / 'runs'
        runs.mkdir(parents=True)
        base = dict(prompt='heap', domain='Algorithms', passage='Repair a heap.', arm='current', effort='medium',
                    state='finished', totalMs=2000, codeChars=120, helpers=['text'], instructionChars=900)
        live = dict(base, model='claude-opus-5-5', commands=[], rejected=[{'command': {}, 'message': 'Too tight.'}],
                    usage=dict(input_tokens=10, cache_read_input_tokens=90, output_tokens=40), costUsd=.01)
        (runs / 'heap--current--claude.json').write_text(json.dumps(live))
        replay = dict(live, commands=[{'op': 'panel'}], rejected=[], replayOf='heap--current--claude.json')
        (runs / 'heap--current--claude--replay.json').write_text(json.dumps(replay))
        (runs / 'heap--current--sol.json').write_text(json.dumps(dict(
            base, model='gpt-6.2-sol', commands=[{'op': 'panel'}], rejected=[], usage=dict(input_tokens=70, output_tokens=30))))
        patch = mock.patch.object(library_ablation, 'STORE', self.store)
        patch.start()
        self.addCleanup(patch.stop)

    def test_live_attempts_and_replays_stay_separate(self):
        result = library_ablation.study('pilot')
        runs = {r['run']: r for r in result['runs']}
        self.assertEqual(result['studies'], ['pilot'])
        live = runs['heap--current--claude']
        self.assertEqual((live['figure'], live['rejected'], live['tokens']), (False, ['Too tight.'], dict(input=100, output=40)))
        self.assertEqual(runs['heap--current--claude--replay']['replayOf'], 'heap--current--claude.json')
        self.assertEqual(runs['heap--current--sol']['model'], 'sol')
        with self.assertRaises(ValueError):
            library_ablation.study('../pilot')

    def test_reader_notes_append_and_name_a_saved_figure(self):
        library_ablation.judge('pilot', 'heap', 'heap--current--sol', 'The orange item is easy to follow.')
        library_ablation.judge('pilot', 'heap', '', 'Too many words.')
        self.assertEqual([j['choice'] for j in library_ablation.study('pilot')['judgments']], ['heap--current--sol', ''])
        for prompt, choice, note in [('heap', 'missing', 'x'), ('other', '', 'x'), ('heap', '', ' ')]:
            with self.assertRaises(ValueError):
                library_ablation.judge('pilot', prompt, choice, note)


if __name__ == '__main__':
    unittest.main()
