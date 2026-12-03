import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import events
from presentation import edited_panels
import review_studio
import visual_review
from evaluation.human import capture


class VisualRevisionTests(unittest.TestCase):
    def test_an_anchor_copied_as_the_formula_reads_matches_the_escaped_program(self):
        # retry-3, fourier-coefficient-slash head-a: Sol sent find '\frac{2/\pi}{1/2}'. The program holds '\\frac{2/\\pi}{1/2}'.
        from presentation import edited_panels
        panel=dict(op='panel',id='a',kind='vector',height=200,headline='One Coefficient',
                   program="fig.text(40,60,'$b_1=\\\\frac{2/\\\\pi}{1/2}$',18);fig.text(40,120,'$x$ and $x$',18);")
        change=dict(op='editVector',id='a',edits=[dict(find='\\frac{2/\\pi}{1/2}',put='\\frac{\\frac{2}{\\pi}}{\\frac{1}{2}}')])
        result=next(e for e in events([json.dumps(change)],scene=[panel]) if e['type']=='command')
        self.assertIn("'$b_1=\\\\frac{\\\\frac{2}{\\\\pi}}{\\\\frac{1}{2}}$'",result['command']['program'])
        self.assertIn('aria-label="$b_1=\\frac{\\frac{2}{\\pi}}{\\frac{1}{2}}$"',result['svg'])
        # An anchor that is in the program as written is used as written.
        raw=dict(panel,program="fig.text(40,60,String.raw`$\\frac{a}{b}$`,18);")
        kept=edited_panels(dict(op='editVector',id='a',edits=[dict(find='\\frac{a}{b}',put='\\frac{b}{a}')]),{'a':raw})[0]
        self.assertEqual(kept['program'],"fig.text(40,60,String.raw`$\\frac{b}{a}$`,18);")
        # retry-3, cache-stride-headline-slash head-c: the anchor wrote each backslash as \; its replacement was plain.
        cache=dict(panel,program="fig.text(16,58,`Line index = $\\\\lfloor \\\\mathrm{address}/${n}\\\\rfloor$`,16);")
        escaped=dict(op='editVector',id='a',edits=[dict(find='$\\u005c\\u005clfloor \\u005c\\u005cmathrm{address}/${n}\\u005c\\u005crfloor$',
                                                         put='$\\\\left\\\\lfloor \\\\frac{\\\\mathrm{address}}{${n}}\\\\right\\\\rfloor$')])
        self.assertEqual(edited_panels(escaped,{'a':cache})[0]['program'],
                         "fig.text(16,58,`Line index = $\\\\left\\\\lfloor \\\\frac{\\\\mathrm{address}}{${n}}\\\\right\\\\rfloor$`,16);")
        # Runs that differ by different factors are not one way of writing the same text.
        mixed=dict(panel,program="fig.text(16,58,'$\\\\alpha\\\\\\\\beta$',16);")
        with self.assertRaisesRegex(ValueError,'occurs 0 times'):
            edited_panels(dict(op='editVector',id='a',edits=[dict(find='\\alpha\\beta',put='x')]),{'a':mixed})
        # A rejected anchor is named with its count, so that the drawer can copy a longer one.
        with self.assertRaisesRegex(ValueError,r'The anchor "\$x\$" occurs 2 times\. Copy a longer fragment that occurs once\.'):
            edited_panels(dict(op='editVector',id='a',edits=[dict(find='$x$',put='$y$')]),{'a':panel})
        with self.assertRaisesRegex(ValueError,r'The anchor "\\\\frac\{9\}" occurs 0 times\.'):
            edited_panels(dict(op='editVector',id='a',edits=[dict(find='\\frac{9}',put='')]),{'a':panel})

    def test_an_edit_can_set_the_headline_with_or_without_a_program_change(self):
        # A long headline made Sol send the whole program again (19 to 33 s in retry-3): the edit command could not change it.
        panel=dict(op='panel',id='a',kind='vector',height=200,headline='A Headline That Runs Far Past the Fifty Characters One Line Holds',
                   program="fig.text(40,30,'Input');")
        only=dict(op='editVector',id='a',headline='Weighted Samples')
        result=next(e for e in events([json.dumps(only)],scene=[panel]) if e['type']=='command')['command']
        self.assertEqual((result['headline'],result['program'],result['height']),('Weighted Samples',panel['program'],200))
        both=dict(only,edits=[dict(find="'Input'",put="'Signal'")],height=240)
        result=next(e for e in events([json.dumps(both)],scene=[panel]) if e['type']=='command')['command']
        self.assertEqual((result['headline'],result['program'],result['height']),('Weighted Samples',"fig.text(40,30,'Signal');",240))
        from presentation import edited_panels
        for bad,reason in ((dict(op='editVector',id='a'),'Supply 1–24 exact program replacements, or a new headline, title or height.'),
                           (dict(op='editVector',id='a',edits=[]),'Supply 1–24 exact program replacements, or a new headline, title or height.'),
                           (dict(op='editVector',id='a',headline='  '),'Expected a headline.'),
                           (dict(op='editVector',id='a',headline=7),'Expected a headline.')):
            with self.assertRaisesRegex(ValueError,reason):
                edited_panels(bad,{'a':panel})
        import harness
        guide=harness.for_turn(harness.input_context([],[panel],'Make the headline shorter.','Show the input.',compact=True))
        self.assertIn('"headline":"New Headline"',guide)
        self.assertIn('To change only the headline, title or height, omit edits.',guide)

    def test_atomic_body_edit_uses_existing_data_and_clears_subtitle(self):
        panel=dict(op='panel',id='a',kind='vector',height=200,headline='Weighted Samples',
                   title='Read These Steps',titleRole='subtitle',data={'sample':43},
                   program="fig.text(40,30,'Input');fig.circle(data.sample,85,6);")
        change=dict(op='editVector',id='a',title='',edits=[dict(find="fig.text(40,30,'Input')",
                    put="fig.section(30,30,520,1,'Observe the Input')")])
        result=next(e for e in events([json.dumps(change)],scene=[panel]) if e['type']=='command')
        self.assertIn('Observe the Input',result['svg'])
        self.assertIn('43',result['svg'])
        self.assertNotIn('titleRole',result['command'])
        self.assertEqual(review_studio.edit_extent([panel],[result['command']]),'body')
        self.assertEqual(review_studio.edit_extent([panel],[dict(panel,title='Other')]),'captions')
        relabeled=dict(panel,program=panel['program'].replace('Input','Signal'))
        self.assertEqual(review_studio.edit_extent([panel],[relabeled]),'labels')
        repeated=list(events([json.dumps(change)*2],scene=[panel]))
        self.assertEqual([e['command'] for e in repeated if e['type']=='command'],[result['command']]*2)
        invalid=dict(change,edits=[*change['edits'],dict(find='missing',put='nothing')])
        with self.assertRaisesRegex(ValueError,'exactly once'):
            edited_panels(invalid,{'a':panel})
        self.assertIn("fig.text(40,30,'Input')",panel['program'])

    def test_visual_suggestions_are_bound_to_model_focus_and_revision(self):
        with TemporaryDirectory() as folder,patch.dict(os.environ,{'AUTOFIG_REVIEW_DB':str(Path(folder)/'studio.db')}),patch.object(capture,'HERE',Path(folder)/'archive'):
            original=review_studio.get('graph-diffusion')
            def fake(objective,png,focus,record,*,model,structured):
                self.assertTrue(png.startswith(b'\x89PNG'))
                self.assertEqual(objective,original['originalObjective'])
                self.assertTrue(structured)
                return dict(decision='revise',trace='The same vertices appear.',observation='The flow is hard to trace.',
                            instruction='Draw the flow on the graph.',preserve='Keep all vertex temperatures.')
            with patch.object(visual_review,'review',side_effect=fake) as reviewer:
                for focus,model in [('','gpt-6-luna'),('','gpt-6-luna'),('Compare states','gpt-6-luna'),('','gpt-6.2-sol')]:
                    self.assertEqual(review_studio.suggest_visual_edit('graph-diffusion','initial',focus,model)['status'],'complete')
                self.assertEqual(reviewer.call_count,3)
            room=review_studio.get('graph-diffusion',export=True)
            self.assertEqual(room['feedback'],original['feedback'])
            suggestion=next(e for e in room['machineEvents'] if e['kind']=='machine-design-end')
            review_studio.post('feedback',dict(room='graph-diffusion',revision='initial',id='assisted',kind='request',model='gpt-6-luna',
                              value='Show the bottleneck.\n\nDraw the flow on the graph.\nPreserve: Keep all vertex temperatures.',
                              suggestions=[suggestion['id']]))
            room=review_studio.get('graph-diffusion',export=True)
            used=next(json.loads(e['value']) for e in room['machineEvents'] if e['kind']=='machine-suggestion-used')
            self.assertEqual(used['readerText'],'Show the bottleneck.')
            capture.import_reader_room(room)
            self.assertEqual(len(list((capture.HERE/'reader-rooms/suggestions/graph-diffusion').glob('*.json'))),3)
            with patch.object(visual_review,'review',side_effect=ValueError('Malformed review')):
                self.assertEqual(review_studio.suggest_visual_edit('graph-diffusion','initial','another focus')['status'],'failed')
            with patch.object(visual_review,'review',side_effect=fake):
                self.assertEqual(review_studio.suggest_visual_edit('graph-diffusion','initial','another focus')['status'],'complete')
