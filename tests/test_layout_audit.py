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


if __name__=='__main__':
    unittest.main()
