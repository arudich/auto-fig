import unittest

import figures
import layout_audit


class LayoutAuditTests(unittest.TestCase):
    def test_reports_text_over_text_and_text_cut_by_its_view(self):
        clean=dict(kind='vector',headline='Two Words',height=200,
                   program="fig.text(200,60,'Alpha label',18); fig.text(200,120,'Beta label',18);")
        found=layout_audit.audit_command(clean)
        self.assertEqual((found['overlaps'],found['clipped'],found['words'],found['labels']),([],[],6,2))
        # The reader asked for a headline that fits on one line: the audit flags one over 50 characters.
        self.assertEqual((found['headlineChars'],found['longHeadline']),(9,False))
        self.assertTrue(layout_audit.audit_command(dict(clean,headline='A Headline That Runs On Well Past What One Line Can Hold'))['longHeadline'])
        # The reader asked for typeset fractions: a slash beside a bracket, root or norm is reported.
        slashed=dict(clean,program=r"""fig.text(200,40,'$y=(x_1+x_2)/2$',18); fig.text(200,80,'SD $=2/\\sqrt{n}$',18);
            fig.text(200,120,'6.8/4 = 1.7 W·m/K',18); fig.text(200,160,'$y=\\frac{x_1+x_2}{2}$',18);""")
        self.assertEqual(layout_audit.audit_command(slashed)['slashDivisions'],['$y=(x_1+x_2)/2$',r'SD $=2/\sqrt{n}$'])
        self.assertEqual(found['slashDivisions'],[])
        # The renderer moves one of two free labels that collide, so nothing is left to report.
        crowded=dict(clean,program="fig.text(200,60,'Alpha label',18); fig.text(215,66,'Beta label',18);")
        self.assertEqual(layout_audit.audit_command(crowded)['overlaps'],[])
        # Two labels in one small box have nowhere to go. The audit reports them.
        boxed=dict(clean,program="draw('rect',{x:140,y:40,width:170,height:50,fill:'#eef3f8'});"+crowded['program'])
        self.assertEqual(layout_audit.audit_command(boxed)['overlaps'],[['Alpha label','Beta label']])
        cut=dict(kind='vector',height=200,fitLabels=False,views=[{'label':'A'},{'label':'B'}],
                 program="draw('text',{x:w-10,y:80,'font-size':18},'Runs past the edge of its view');")
        self.assertEqual(layout_audit.audit_command(cut)['clipped'],['Runs past the edge of its view']*2)

    def test_other_panel_kinds_are_not_audited(self):
        self.assertIsNone(layout_audit.audit_command({'kind':'composition'}))


    def test_a_formula_drawn_over_a_label_and_a_value_that_is_not_a_number_are_reported(self):
        # Sol set a tall fraction of sums on the line above it and printed NaN% for the worked point.
        svg=('<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="220">'
             '<text x="40" y="80" font-size="16" dominant-baseline="middle">Orange mean 4.75 and width 1.06</text>'
             '<g role="img" aria-label="$\\mu_k$"><path transform="translate(40 96) scale(1 -1)" d="M0 -8 L120 -8 L120 30 L0 30 Z"/></g>'
             '<text x="40" y="180" font-size="18" dominant-baseline="middle">P: NaN% Blue</text></svg>')
        found=layout_audit.audit(svg)
        self.assertEqual(found['overlaps'],[['Orange mean 4.75 and width 1.06','$\\mu_k$']])
        self.assertEqual(found['brokenValues'],['P: NaN% Blue'])

    def test_hard_defects_are_sentences_the_drawer_can_act_on(self):
        command=dict(kind='vector',height=260,headline='Split One Point',program="""
            fig.rect({x:20,y:20,width:300,height:200,stroke:colors.neutral.ink,fill:'none'});
            fig.rect({x:330,y:20,width:300,height:200,stroke:colors.neutral.ink,fill:'none'});
            fig.text(40,60,'P: NaN% Blue',18,colors.blue,'start','bold');
            fig.text(40,100,'First unit arrow',16,colors.black,'start');
            fig.text(40,125,'Divide by the length and keep the direction of the column.',16,colors.black,'start');
            fig.text(40,150,'Second unit arrow',16,colors.black,'start');""")
        found=layout_audit.hard_defects(command)
        self.assertEqual(len(found),2)
        self.assertIn('"P: NaN% Blue" shows a value that the program did not compute',found[0])
        self.assertIn('is too long for its frame and crosses the frame border',found[1])
        clean=dict(kind='vector',height=200,headline='Split One Point',program="fig.text(40,60,'P: 33% Blue',18,colors.blue,'start','bold');")
        self.assertEqual(layout_audit.hard_defects(clean),[])
        self.assertIn('no figure',layout_audit.hard_defects(rejection='ParseException: Expected end of text')[0])

if __name__=='__main__':
    unittest.main()
