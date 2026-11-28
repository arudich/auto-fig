import unittest
from xml.etree import ElementTree

import figures


class VectorTests(unittest.TestCase):
    def test_computed_marks_keep_geometry_and_literal_text(self):
        panel=dict(kind='vector',title='Turn',height=400,program="""
          for(let i=0;i<4;i++)draw('circle',{cx:100+40*Math.cos(i*Math.PI/2),cy:50,r:5});
          draw('text',{x:10,y:12},'A < B');
        """)
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(root.attrib['viewBox'],'0 0 1000 400')
        self.assertEqual([round(float(c.attrib['cx'])) for c in list(root)[:4]],[140,100,60,100])
        self.assertEqual(root[-1].text,'A < B')

    def test_couplings_uses_the_same_matrix_for_edges_cells_and_labels(self):
        def snapshot(vertices, matrix):
            program=f'fig.couplings({vertices!r},{matrix!r},[400,35,150],[0,1])'
            return list(ElementTree.fromstring(figures.render(dict(kind='vector',title='State',program=program))))
        before=snapshot([['A',50,80],['B',130,35],['C',210,80]],[[2,-1,0],[-1,2,-1],[0,-1,2]])
        after=snapshot([['A',50,80],['C',210,80]],[[1.5,-.5],[-.5,1.5]])
        self.assertEqual(sum(mark.tag.endswith('}line') for mark in before),2)
        edges=[mark for mark in after if mark.tag.endswith('}line')]
        self.assertEqual([(e.get('x1'),e.get('x2')) for e in edges],[('50','210')])
        self.assertEqual(sum(mark.text=='-0.5' for mark in after),2)
        self.assertNotIn('B',[mark.text for mark in after])

    def test_local_arrow_marker_inherits_stroke(self):
        root=ElementTree.fromstring(figures.render(dict(kind='vector',title='Direction',program=
            "draw('line',{x1:0,y1:0,x2:8,y2:8,stroke:'teal','marker-end':'url(#arrow)'})")))
        self.assertEqual(root[0][0][0].get('fill'),'teal')
        self.assertEqual(root[1].get('marker-end'),'url(#'+root[0][0].get('id')+')')

    def test_active_markup_and_external_paints_are_rejected(self):
        for program in ["draw('line',{'marker-end':'url(https://example.org)'})","draw('script',{},'x')","draw('rect',{onclick:'x'})","draw('rect',{fill:'url(elsewhere)'})"]:
            with self.subTest(program=program),self.assertRaises(ValueError):
                figures.render(dict(kind='vector',title='Probe',program=program))

    def test_runaway_program_stops_and_the_next_panel_renders(self):
        with self.assertRaisesRegex(ValueError,'interrupted|timed out'):
            figures.render(dict(kind='vector',title='Loop',program='while(true){}'))
        svg=figures.render(dict(kind='vector',title='Next',program="draw('text',{x:10,y:20},'Ready')"))
        self.assertIn('Ready',svg)

    def test_text_accepts_numeric_letter_spacing(self):
        panel=dict(kind='vector',title='Key',program="draw('text',{x:5,y:20,'letter-spacing':1.2},'Outcome')")
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(root[0].attrib['letter-spacing'],'1.2')
        with self.assertRaises(ValueError):
            figures.render(dict(panel,program="draw('text',{'letter-spacing':'inherit'},'Outcome')"))

    def test_snapshots_share_coordinates_inside_separate_clipped_viewports(self):
        panel = dict(kind='vector', title='Observe a change',
                     program="fig.snapshots([20,30,600,300],[{label:'Start',v:2},{label:'Stop',v:7}],"
                             "s=>fig.text(50,60,s.v))")
        root = ElementTree.fromstring(figures.render(panel))
        views = root.findall('{*}svg')
        self.assertEqual(len(views), 2)
        self.assertLess(float(views[0].get('y')) + float(views[0].get('height')), float(views[1].get('y')))
        self.assertEqual([v.get('overflow') for v in views], ['hidden', 'hidden'])
        self.assertEqual([(v[0].get('x'), v[0].get('y'), v[0].text) for v in views],
                         [('50','60','2'), ('50','60','7')])
