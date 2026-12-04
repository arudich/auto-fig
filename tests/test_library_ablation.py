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

    def test_glance_deck_shows_one_figure_for_a_draw_turn_the_one_it_ended_with(self):
        # The reader scores each figure once. A turn with an automatic redraw has two pictures and ends with one of them.
        runs, figures = self.store / 'turns' / 'runs', self.store / 'turns' / 'figures'
        runs.mkdir(parents=True)
        figures.mkdir()
        save = lambda name, **more: ((runs / (name + '.json')).write_text(json.dumps(dict(prompt=name.split('--')[0], **more))),
                                     (figures / (name + '.png')).write_bytes(b'png'))
        save('clean--first--sol', arm='first')
        save('fixed--first--sol', arm='first')
        save('fixed--auto--sol', arm='auto', retryOf='fixed--first--sol.json', kept='retry')
        save('same--first--sol', arm='first')
        save('same--auto--sol', arm='auto', retryOf='same--first--sol.json', kept='first')
        (runs / 'lost--first--sol.json').write_text(json.dumps(dict(prompt='lost', arm='first')))   # Rejected: no picture.
        save('lost--auto--sol', arm='auto', retryOf='lost--first--sol.json', kept='retry')
        self.assertEqual(library_ablation.glance_deck('turns')['runs'],
                         ['clean--first--sol', 'fixed--auto--sol', 'lost--auto--sol', 'same--first--sol'])

    def test_glance_deck_hides_scored_figures_and_replays_and_keeps_the_latest_score(self):
        figures = self.store / 'pilot' / 'figures'
        figures.mkdir()
        for name in ('heap--current--sol', 'heap--current--claude--replay'):
            (figures / (name + '.png')).write_bytes(b'png')
        # The Claude draw was rejected, so its replay is scored in its place.
        self.assertEqual(library_ablation.glance_deck('pilot')['runs'], ['heap--current--claude--replay', 'heap--current--sol'])
        (figures / 'heap--current--claude.png').write_bytes(b'png')
        self.assertEqual(library_ablation.glance_deck('pilot')['runs'], ['heap--current--claude', 'heap--current--sol'])
        (figures / 'heap--current--claude.png').unlink()
        library_ablation.glance('pilot', 'heap--current--claude--replay', 5)
        library_ablation.glance('pilot', 'heap--current--sol', 2, 2003.4)
        entry = library_ablation.glance('pilot', 'heap--current--sol', 4, 2001, ' The title sits too far from the figure. ')
        self.assertEqual((entry['score'], entry['outOf'], entry['viewedMs']), (4, 5, 2001))
        self.assertEqual(library_ablation.study('pilot')['glances'],
                         {'heap--current--claude--replay': dict(score=5, note=''),
                          'heap--current--sol': dict(score=4, note='The title sits too far from the figure.')})
        self.assertEqual(library_ablation.glance_deck('pilot')['runs'], [])
        self.assertEqual(len((self.store / 'pilot' / 'glances.jsonl').read_text().splitlines()), 3)
        self.assertNotIn('viewedMs', library_ablation.glance('pilot', 'heap--current--sol', 5))
        for run, score, note in (('heap--current--claude', 2, ''), ('heap--current--sol', 6, ''),
                                 ('heap--current--sol', '3', ''), ('heap--current--sol', 3, 'x' * 4001)):
            with self.assertRaises(ValueError):
                library_ablation.glance('pilot', run, score, None, note)


if __name__ == '__main__':
    unittest.main()
