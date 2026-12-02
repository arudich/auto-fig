import unittest

import figures
import layout_audit


class LayoutAuditTests(unittest.TestCase):
    def test_reports_text_over_text_and_text_cut_by_its_view(self):
        clean=dict(kind='vector',headline='Two Words',height=200,
                   program="fig.text(200,60,'Alpha label',18); fig.text(200,120,'Beta label',18);")
        found=layout_audit.audit_command(clean)
        self.assertEqual((found['overlaps'],found['clipped'],found['words'],found['labels']),([],[],6,2))
        crowded=dict(clean,program="fig.text(200,60,'Alpha label',18); fig.text(215,66,'Beta label',18);")
        self.assertEqual(layout_audit.audit_command(crowded)['overlaps'],[['Alpha label','Beta label']])
        cut=dict(kind='vector',height=200,fitLabels=False,views=[{'label':'A'},{'label':'B'}],
                 program="draw('text',{x:w-10,y:80,'font-size':18},'Runs past the edge of its view');")
        self.assertEqual(layout_audit.audit_command(cut)['clipped'],['Runs past the edge of its view']*2)

    def test_other_panel_kinds_are_not_audited(self):
        self.assertIsNone(layout_audit.audit_command({'kind':'composition'}))


if __name__=='__main__':
    unittest.main()
