import re
import unittest

import figures
import layout_audit
from vector_labels import text_box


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
        # The reader: "it should provide enough info about the error.  How long the text was that exceeded the figure, etc."
        self.assertRegex(found[1],r'is \d+ units wide and \d+ units high\. Its frame is 300 units wide and 200 units high\. The label crosses the right border by \d+ units\. From where the label starts, the frame has room for 274 units, about \d+ characters')
        clean=dict(kind='vector',height=200,headline='Split One Point',program="fig.text(40,60,'P: 33% Blue',18,colors.blue,'start','bold');")
        self.assertEqual(layout_audit.hard_defects(clean),[])
        self.assertIn('no figure',layout_audit.hard_defects(rejection='ParseException: Expected end of text')[0])

    def test_softer_defects_carry_their_measurements(self):
        # The reader: "if we detect defects that aren't strong enough to fail outright, we should still report them back".
        svg=('<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="260" viewBox="0 40 1000 260">'
             '<text x="40" y="100" font-size="18">Blue arrows show the first step</text>'
             '<text x="60" y="104" font-size="18">Orange dots mark each sample</text>'
             '<text x="800" y="200" font-size="18">This sentence passes the right edge</text>'
             '<text x="40" y="290" font-size="16">Rate = (a+b)/(c+d)</text></svg>')
        found=layout_audit.soft_defects(found=layout_audit.audit(svg,'A Headline That Runs Far Past the Fifty Characters One Line Holds'))
        self.assertEqual(len(found),4,found)
        self.assertRegex(found[0],r'^The label "This sentence passes the right edge" is cut off\. It passes the right edge of its drawing area by \d+ units\.')
        self.assertRegex(found[1],r'^The labels "Blue arrows show the first step" and "Orange dots mark each sample" overlap by \d+ units across and \d+ units down\.')
        self.assertIn('writes a division with a slash',found[2])
        self.assertEqual(found[3],'The headline has 65 characters. One line holds 50. Make it shorter.')

    def test_turned_axis_title_is_measured_as_turned(self):
        # Measured as a horizontal label, this title reached across the chart frame and caused a retry that shortened it.
        command=dict(kind='vector',height=420,headline='Momentum',program="""
            fig.rect({x:60,y:20,width:400,height:380,stroke:colors.neutral.ink,fill:'none'});
            draw('text',{x:40,y:210,transform:'rotate(-90 40 210)','text-anchor':'middle','dominant-baseline':'middle','font-size':15},'Across the Valley');""")
        found=layout_audit.audit_command(command)
        self.assertEqual((found['outside'],found['crossed'],found['clipped']),([],[],[]))
        self.assertEqual(layout_audit.hard_defects(command)+layout_audit.soft_defects(command),[])
        box=text_box({'x':'40','y':'210','transform':'rotate(-90 40 210)','text-anchor':'middle','dominant-baseline':'middle','font-size':'15'},'Across the Valley')
        self.assertLess(box[2]-box[0],30);self.assertGreater(box[3]-box[1],100)

    def test_a_formula_drawn_slightly_smaller_is_not_reported_and_a_visible_shrink_is(self):
        # A live redraw answered a report of 94% by writing the formula at 87%. Only a shrink a reader can see is reported.
        svg=lambda scale:('<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="200"><g role="img" aria-label="$a+b$">'
                          f'<path d="M0 0L200 0L200 20Z" transform="translate(40 80) scale({scale} -{scale})"/></g></svg>')
        self.assertEqual(layout_audit.soft_defects(found=layout_audit.audit(svg(.94))),[])
        found=layout_audit.soft_defects(found=layout_audit.audit(svg(.8)))
        self.assertEqual(found,['The formula "$a+b$" is 200 units wide and 20 units high at its size. That was too wide for its frame, '
                                'so the renderer drew it at 80% of its size. Give the formula that room and keep its size.'])

if __name__=='__main__':
    unittest.main()
