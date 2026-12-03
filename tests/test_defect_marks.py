"""The machine check's findings are placed on the exported PNG, and a redraw is compared with its first draw.

The reader: "it's hard for me to tell what defect was flagged and what defect was fixed" and "I would like to
see the section of the plot that got flagged programmatically outlined".
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import defect_marks
import layout_audit
import library_ablation
from browser_runtime import browser_executable, browser_unavailable

CARD = "fig.rect({x:20,y:20,width:300,height:200,stroke:colors.neutral.ink,fill:'none'});"
CLEAN = dict(op='panel', id='main', kind='vector', height=260, headline='Split One Point',
             program=CARD + "fig.text(40,60,'P: 33% Blue',18,colors.blue,'start','bold');")
BROKEN = dict(CLEAN, program=CARD + "fig.text(700,160,'P: NaN% Blue',18,colors.blue,'start','bold');")
LONG = dict(CLEAN, headline='A Headline That Runs Far Past the Fifty Characters One Line Holds')
PLACED = dict(height=600, images=[[38, 100, 924, 240.24]], headline=[38, 20, 700, 90])   # The plate is 1000 units wide.
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">'
       '<text x="40" y="60" font-size="16">Heater power</text><text x="100" y="62" font-size="16">100%</text>'
       '<text x="40" y="150" font-size="16">a/(b+c)</text></svg>')


def finding(kind, labels, box, level='soft'):
    return dict(level=level, kind=kind, labels=labels, box=box, message=kind)


def checked(defects, places=(), headline=None, height=600):
    return dict(defects=defects, places=[list(p) for p in places], headline=headline, height=height)


class ReportTests(unittest.TestCase):
    def test_each_finding_has_the_sentence_the_drawer_gets_and_the_box_of_its_labels(self):
        found = layout_audit.audit(SVG)
        report = layout_audit.report(found=found)
        self.assertEqual([d['message'] for d in report['defects']], layout_audit.soft_defects(found=found))
        places = dict(map(tuple, ((label, tuple(box)) for label, box in report['places'])))
        overlap, slash = report['defects']
        self.assertEqual((overlap['kind'], overlap['labels'], slash['kind']), ('overlap', ['Heater power', '100%'], 'slash'))
        heater, percent = places['Heater power'], places['100%']
        # The overlap's box holds both labels; the slash division's box is its own label.
        self.assertEqual(overlap['box'], [min(heater[0], percent[0]), min(heater[1], percent[1]), max(heater[2], percent[2]), max(heater[3], percent[3])])
        self.assertEqual(tuple(slash['box']), places['a/(b+c)'])
        self.assertEqual(report['view'], [0, 0, 400, 200])

    def test_a_hard_finding_comes_first_and_a_long_headline_has_no_canvas_box(self):
        report = layout_audit.report(dict(BROKEN, headline=LONG['headline']))
        self.assertEqual([(d['level'], d['kind']) for d in report['defects']], [('hard', 'value'), ('soft', 'headline')])
        self.assertEqual(report['defects'][0]['message'], layout_audit.hard_defects(BROKEN)[0])
        self.assertIsNone(report['defects'][1]['box'])
        self.assertIsNone(layout_audit.report(dict(op='panel', kind='frames')))


class MarksTests(unittest.TestCase):
    def test_a_canvas_box_becomes_a_fraction_of_the_png_and_the_headline_takes_the_plate_s_box(self):
        found = defect_marks.marks(dict(BROKEN, headline=LONG['headline']), PLACED)
        value, headline = found['defects']
        # The renderer trims the canvas to 1000 by 250 units from row 10. It goes in a slot 924 by 240.24 at (38, 100):
        # one unit is 0.924 plate units, and the 231 units of height sit in the middle of the slot.
        report = layout_audit.report(BROKEN)
        canvas = report['defects'][0]['box']
        self.assertEqual(report['view'], [0, 10, 1000, 250])
        self.assertAlmostEqual(value['box'][0], (38 + canvas[0] * .924) / 1000, places=3)
        self.assertAlmostEqual(value['box'][3], (100 + 4.62 + (canvas[3] - 10) * .924) / 600, places=3)
        self.assertTrue(.68 < value['box'][0] < .7 and .3 < value['box'][1] < value['box'][3] < .45, value['box'])
        self.assertEqual(headline['box'], [.038, round(20 / 600, 4), .7, .15])
        self.assertEqual((found['height'], found['headline']), (600, headline['box']))
        self.assertIn(['P: NaN% Blue', value['box']], found['places'])

    def test_a_command_the_check_does_not_read_has_no_marks(self):
        self.assertIsNone(defect_marks.marks(dict(op='panel', kind='frames'), PLACED))
        self.assertIsNone(defect_marks.marks(CLEAN, dict(PLACED, images=[])))


class OutcomeTests(unittest.TestCase):
    def test_a_finding_is_left_when_the_redraw_has_the_same_kind_on_the_same_labels(self):
        box, moved = [.1, .1, .3, .2], [.5, .5, .7, .6]
        first = checked([finding('crossed', ['Shadow'], box), finding('overlap', ['A', 'B'], box)])
        later = checked([finding('overlap', ['B', 'A'], moved), finding('slash', ['x/(y)'], box)], [('Shadow', moved)])
        result = defect_marks.outcome(first, later)
        self.assertEqual(result['then'], [dict(status='fixed', box=moved, how='label'), dict(status='left', box=moved, how='defect', now=0)])
        self.assertEqual(result['new'], [1])

    def test_a_fixed_label_is_shown_where_it_is_now_or_at_its_closest_rewording_or_at_its_first_place(self):
        box = [.1, .2, .3, .3]
        first = checked([finding('crossed', ['Total'], box), finding('slash', ['rate = a/(b+c) per second'], box),
                         finding('small', ['A note that is gone'], box), finding('headline', ['Long'], [0, 0, .9, .1])], height=600)
        later = checked([], [('Total', [.8, .8, .9, .9]), ('Total', [.12, .22, .3, .3]), ('rate = $\\frac{a}{b+c}$ per second', [.4, .4, .6, .5])],
                        headline=[0, 0, .5, .05], height=1200)
        then = defect_marks.outcome(first, later)['then']
        self.assertEqual(then[0], dict(status='fixed', box=[.12, .22, .3, .3], how='label'))   # Of two equal labels, the nearer one.
        self.assertEqual(then[1], dict(status='fixed', box=[.4, .4, .6, .5], how='reworded'))
        # The redraw is twice as tall, so the same place is half as far down its picture.
        self.assertEqual(then[2], dict(status='fixed', box=[.1, .1, .3, .15], how='place'))
        self.assertEqual(then[3], dict(status='fixed', box=[0, 0, .5, .05], how='reworded'))

    def test_a_long_headline_that_is_still_long_is_left_whatever_its_words(self):
        first = checked([finding('headline', ['One long headline'], [0, 0, .9, .1])])
        later = checked([finding('headline', ['Another long headline'], [0, 0, .8, .1])], headline=[0, 0, .8, .1])
        self.assertEqual(defect_marks.outcome(first, later), dict(then=[dict(status='left', box=[0, 0, .8, .1], how='defect', now=0)], new=[]))


class StudyTests(unittest.TestCase):
    def test_the_study_gives_each_figure_its_findings_and_each_redraw_its_outcome(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(library_ablation, 'STORE', Path(folder)):
            runs, figures = Path(folder) / 'pilot' / 'runs', Path(folder) / 'pilot' / 'figures'
            runs.mkdir(parents=True)
            figures.mkdir()
            base = dict(prompt='heap', passage='Repair a heap.', model='gpt-6.2-sol', commands=[CLEAN], usage={})
            box = [.1, .2, .3, .3]
            saved = dict(first=(dict(base, arm='first'), checked([finding('crossed', ['Total'], box)])),
                         again=(dict(base, arm='retry-a', retryOf='heap--first--sol.json', defects=['Hard.'], softDefects=['Soft.']),
                                checked([], [('Total', [.4, .2, .6, .3])])),
                         old=(dict(base, arm='retry-b', retryOf='heap--first--sol.json'), dict(checked([]), stale=True)))
            for name, (record, marks) in saved.items():
                (runs / f"heap--{record['arm']}--sol.json").write_text(json.dumps(record))
                (figures / f"heap--{record['arm']}--sol.marks.json").write_text(json.dumps(marks))
            found = {r['arm']: r for r in library_ablation.study('pilot')['runs']}
        self.assertEqual(found['first']['marks'], [dict(level='soft', kind='crossed', message='crossed', box=box)])
        self.assertEqual((found['first']['outcome'], found['first']['plateHeight']), (None, 600))
        self.assertEqual(found['retry-a']['outcome'], dict(then=[dict(status='fixed', box=[.4, .2, .6, .3], how='label')], new=[]))
        self.assertEqual((found['retry-a']['retryOf'], found['retry-a']['reported']), ('heap--first--sol', ['Hard.', 'Soft.']))
        # A picture drawn by an older renderer is not outlined with today's findings.
        self.assertEqual((found['retry-b']['marks'], found['retry-b']['outcome']), (None, None))


@unittest.skipUnless(browser_executable(), browser_unavailable())
class ExportedPlaceTests(unittest.TestCase):
    def test_the_box_of_a_flagged_label_lies_on_that_label_in_the_exported_png(self):
        from PIL import Image
        from export_trial import export
        with tempfile.TemporaryDirectory() as folder:
            placement, png = {}, Path(folder) / 'figure.png'
            export(dict(commands=[dict(BROKEN, headline=LONG['headline'])]), png, placement=placement)
            found = defect_marks.marks(dict(BROKEN, headline=LONG['headline']), placement)
            with Image.open(png) as image:
                picture = image.convert('RGB')
        wide, tall = picture.size
        self.assertEqual((placement['images'][0][0], placement['images'][0][2], round(tall / wide * 1000)), (38, 924, placement['height']))
        value, headline = [d['box'] for d in found['defects']]
        blue = lambda pixel: pixel[2] > pixel[0] + 40   # The flagged label is the only blue ink.
        inked = [(x / wide, y / tall) for y in range(0, tall, 2) for x in range(0, wide, 2) if blue(picture.getpixel((x, y)))]
        self.assertTrue(inked)
        slack = .004
        self.assertTrue(all(value[0] - slack <= x <= value[2] + slack and value[1] - slack <= y <= value[3] + slack for x, y in inked),
                        (value, min(inked), max(inked)))
        self.assertGreater(max(x for x, _ in inked) - min(x for x, _ in inked), .7 * (value[2] - value[0]))
        # The headline's box holds the dark headline ink, which is on two lines above the panel.
        dark = [(x / wide, y / tall) for y in range(0, int(tall * placement['images'][0][1] / placement['height']), 3)
                for x in range(0, wide, 3) if sum(picture.getpixel((x, y))) < 200]
        self.assertTrue(dark and all(headline[0] - slack <= x <= headline[2] + slack and headline[1] - slack <= y <= headline[3] + slack for x, y in dark),
                        (headline, min(dark), max(dark)))


if __name__ == '__main__':
    unittest.main()
